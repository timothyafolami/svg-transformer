"""SVG parser implementation."""

import re
import time
from typing import Union, Optional, Dict, Any
from pathlib import Path
from io import IOBase, StringIO
from urllib.parse import urlparse
from xml.etree.ElementTree import Element

try:
    from lxml import etree
    from lxml.etree import XMLSyntaxError
    LXML_AVAILABLE = True
except ImportError:
    import xml.etree.ElementTree as etree
    from xml.parsers.expat import ExpatError as XMLSyntaxError
    LXML_AVAILABLE = False

from defusedxml import ElementTree as safe_etree

from .interfaces import Parser, ConfigManager
from .feature_detector import SVGFeatureDetector
from ..models.document import (
    SVGDocument, ViewBox, Dimensions, ExternalReference, 
    StyleSheet, DocumentMetadata
)
from ..models.results import ValidationResult
from ..exceptions import ParseError, ValidationError


class SVGParser(Parser):
    """Advanced SVG parser with comprehensive validation and feature detection."""
    
    # SVG namespace and common namespaces
    SVG_NAMESPACE = "http://www.w3.org/2000/svg"
    XLINK_NAMESPACE = "http://www.w3.org/1999/xlink"
    
    NAMESPACES = {
        'svg': SVG_NAMESPACE,
        'xlink': XLINK_NAMESPACE,
        'xml': 'http://www.w3.org/XML/1998/namespace'
    }
    
    # SVG version patterns
    SVG_VERSION_PATTERN = re.compile(r'(\d+)\.(\d+)')
    
    # Dimension unit patterns
    DIMENSION_PATTERN = re.compile(r'^([+-]?(?:\d+\.?\d*|\.\d+))([a-z%]*)$', re.IGNORECASE)
    
    def __init__(self, config_manager: ConfigManager):
        """Initialize parser with configuration.
        
        Args:
            config_manager: Configuration manager instance
        """
        self.config = config_manager
        self.strict_mode = config_manager.get('validation.strict_mode', False)
        self.check_external_refs = config_manager.get('validation.check_external_refs', True)
        
        # Initialize feature detector
        self.feature_detector = SVGFeatureDetector(config_manager)
        
        # Register namespaces for lxml
        if LXML_AVAILABLE:
            for prefix, uri in self.NAMESPACES.items():
                etree.register_namespace(prefix, uri)
    
    def parse(self, svg_input: Union[str, Path, IOBase]) -> SVGDocument:
        """Parse SVG input into document model.
        
        Args:
            svg_input: SVG content as string, file path, or file object
            
        Returns:
            Parsed SVG document
            
        Raises:
            ParseError: If parsing fails
        """
        start_time = time.time()
        
        try:
            # Read SVG content
            svg_content, source_file, file_size = self._read_svg_input(svg_input)
            
            # Parse XML with security considerations
            root = self._parse_xml(svg_content)
            
            # Validate it's an SVG document
            if not self._is_svg_root(root):
                raise ParseError("Document root is not an SVG element")
            
            # Extract document components
            viewbox = self._extract_viewbox(root)
            dimensions = self._extract_dimensions(root)
            external_refs = self._extract_external_references(root)
            styles = self._extract_styles(root)
            metadata = self._create_metadata(root, source_file, file_size, time.time() - start_time)
            
            # Create SVG document
            svg_doc = SVGDocument(
                root=root,
                viewbox=viewbox,
                dimensions=dimensions,
                external_refs=external_refs,
                styles=styles,
                metadata=metadata,
                is_parsed=True
            )
            
            # Analyze features
            features = self.feature_detector.analyze_features(svg_doc)
            svg_doc.features = features
            
            return svg_doc
            
        except XMLSyntaxError as e:
            raise ParseError(f"XML parsing error: {e}", {'line': getattr(e, 'lineno', None)})
        except Exception as e:
            if isinstance(e, ParseError):
                raise
            raise ParseError(f"Unexpected parsing error: {e}")
    
    def validate(self, svg_doc: SVGDocument) -> ValidationResult:
        """Validate SVG document against specifications.
        
        Args:
            svg_doc: SVG document to validate
            
        Returns:
            Validation result with errors and warnings
        """
        result = ValidationResult(is_valid=True)
        
        try:
            # Basic structure validation
            self._validate_structure(svg_doc, result)
            
            # SVG version validation
            self._validate_version(svg_doc, result)
            
            # Dimension validation
            self._validate_dimensions(svg_doc, result)
            
            # External reference validation
            if self.check_external_refs:
                self._validate_external_references(svg_doc, result)
            
            # Content validation
            self._validate_content(svg_doc, result)
            
            # Mark as validated
            svg_doc.is_validated = True
            
        except Exception as e:
            result.add_error(f"Validation error: {e}")
        
        return result
    
    def _read_svg_input(self, svg_input: Union[str, Path, IOBase]) -> tuple[str, Optional[Path], Optional[int]]:
        """Read SVG content from various input types.
        
        Args:
            svg_input: SVG input source
            
        Returns:
            Tuple of (content, source_file, file_size)
        """
        if isinstance(svg_input, Path):
            # Explicit Path object - treat as file path
            if not svg_input.exists():
                raise ParseError(f"SVG file not found: {svg_input}")
            
            try:
                content = svg_input.read_text(encoding='utf-8')
                return content, svg_input, svg_input.stat().st_size
            except UnicodeDecodeError:
                # Try with different encodings
                for encoding in ['latin-1', 'cp1252']:
                    try:
                        content = svg_input.read_text(encoding=encoding)
                        return content, svg_input, svg_input.stat().st_size
                    except UnicodeDecodeError:
                        continue
                raise ParseError(f"Cannot decode SVG file: {svg_input}")
            except Exception as e:
                raise ParseError(f"Cannot read SVG file: {e}")
        
        elif isinstance(svg_input, str):
            # String input - could be file path or SVG content
            # Check if it looks like SVG content (starts with < or <?xml)
            stripped = svg_input.strip()
            if stripped.startswith(('<', '<?xml')):
                # Treat as SVG content
                return svg_input, None, len(svg_input.encode('utf-8'))
            else:
                # Treat as file path
                path = Path(svg_input)
                if not path.exists():
                    raise ParseError(f"SVG file not found: {path}")
                
                try:
                    content = path.read_text(encoding='utf-8')
                    return content, path, path.stat().st_size
                except UnicodeDecodeError:
                    # Try with different encodings
                    for encoding in ['latin-1', 'cp1252']:
                        try:
                            content = path.read_text(encoding=encoding)
                            return content, path, path.stat().st_size
                        except UnicodeDecodeError:
                            continue
                    raise ParseError(f"Cannot decode SVG file: {path}")
                except Exception as e:
                    raise ParseError(f"Cannot read SVG file: {e}")
        
        elif isinstance(svg_input, IOBase):
            # File object
            try:
                content = svg_input.read()
                if isinstance(content, bytes):
                    content = content.decode('utf-8')
                return content, None, len(content.encode('utf-8'))
            except Exception as e:
                raise ParseError(f"Cannot read from file object: {e}")
        
        else:
            raise ParseError(f"Unsupported input type: {type(svg_input)}")
    
    def _parse_xml(self, svg_content: str) -> Element:
        """Parse XML content with security considerations.
        
        Args:
            svg_content: SVG content string
            
        Returns:
            Parsed XML root element
        """
        # Use defusedxml for security
        try:
            if LXML_AVAILABLE:
                # Use lxml for better performance and features
                parser = etree.XMLParser(
                    no_network=True,  # Disable network access
                    resolve_entities=False,  # Disable entity resolution
                    strip_cdata=False,
                    recover=False  # Don't recover from errors for strict parsing
                )
                root = etree.fromstring(svg_content.encode('utf-8'), parser)
            else:
                # Fallback to defusedxml
                root = safe_etree.fromstring(svg_content)
            
            return root
            
        except (XMLSyntaxError, Exception) as e:
            # Catch both XMLSyntaxError and other XML parsing exceptions
            if "XMLSyntaxError" in str(type(e)) or "XML" in str(e):
                raise ParseError(f"Invalid XML syntax: {e}")
            else:
                raise ParseError(f"XML parsing error: {e}")
    
    def _is_svg_root(self, root: Element) -> bool:
        """Check if root element is an SVG element.
        
        Args:
            root: XML root element
            
        Returns:
            True if root is SVG element
        """
        # Check tag name (with or without namespace)
        tag = root.tag
        return (tag == 'svg' or 
                tag == f'{{{self.SVG_NAMESPACE}}}svg' or
                tag.endswith('}svg'))
    
    def _extract_viewbox(self, root: Element) -> Optional[ViewBox]:
        """Extract viewBox from SVG root element.
        
        Args:
            root: SVG root element
            
        Returns:
            ViewBox instance or None
        """
        viewbox_attr = root.get('viewBox')
        if not viewbox_attr:
            return None
        
        try:
            return ViewBox.from_string(viewbox_attr)
        except ValueError as e:
            # Log warning but don't fail parsing
            return None
    
    def _extract_dimensions(self, root: Element) -> Optional[Dimensions]:
        """Extract width and height from SVG root element.
        
        Args:
            root: SVG root element
            
        Returns:
            Dimensions instance or None
        """
        width_attr = root.get('width')
        height_attr = root.get('height')
        
        if not width_attr and not height_attr:
            return None
        
        width, width_units = self._parse_dimension(width_attr) if width_attr else (None, 'px')
        height, height_units = self._parse_dimension(height_attr) if height_attr else (None, 'px')
        
        # Use the first unit found, or 'px' as default
        units = width_units if width_units != 'px' else height_units
        
        return Dimensions(width=width, height=height, units=units)
    
    def _parse_dimension(self, dim_str: str) -> tuple[Optional[float], str]:
        """Parse dimension string into value and units.
        
        Args:
            dim_str: Dimension string like "100px" or "50%"
            
        Returns:
            Tuple of (value, units)
        """
        if not dim_str:
            return None, 'px'
        
        match = self.DIMENSION_PATTERN.match(dim_str.strip())
        if not match:
            return None, 'px'
        
        value_str, units = match.groups()
        
        try:
            value = float(value_str)
            units = units.lower() if units else 'px'
            return value, units
        except ValueError:
            return None, 'px'
    
    def _extract_external_references(self, root: Element) -> list[ExternalReference]:
        """Extract external references from SVG document.
        
        Args:
            root: SVG root element
            
        Returns:
            List of external references
        """
        refs = []
        
        # Find all elements with href or xlink:href attributes
        for elem in root.iter():
            # Check for href attributes
            href = elem.get('href') or elem.get(f'{{{self.XLINK_NAMESPACE}}}href')
            if href and self._is_external_reference(href):
                ref_type = self._determine_reference_type(elem, href)
                refs.append(ExternalReference(type=ref_type, url=href))
            
            # Check for CSS @import and url() references
            style = elem.get('style')
            if style:
                css_refs = self._extract_css_references(style)
                refs.extend(css_refs)
        
        # Check for stylesheet links
        for elem in root.iter():
            # Safely handle elem.tag which might not be a string
            tag_name = str(elem.tag) if elem.tag is not None else ''
            if tag_name.endswith('style') or tag_name == 'style':
                if elem.text:
                    css_refs = self._extract_css_references(elem.text)
                    refs.extend(css_refs)
        
        return refs
    
    def _is_external_reference(self, href: str) -> bool:
        """Check if href is an external reference.
        
        Args:
            href: Reference URL
            
        Returns:
            True if external reference
        """
        if not href:
            return False
        
        # Skip internal references (fragments)
        if href.startswith('#'):
            return False
        
        # Skip data URIs (they're embedded)
        if href.startswith('data:'):
            return False
        
        return True
    
    def _determine_reference_type(self, elem: Element, href: str) -> str:
        """Determine the type of external reference.
        
        Args:
            elem: Element containing the reference
            href: Reference URL
            
        Returns:
            Reference type string
        """
        tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
        
        if tag in ['image', 'img']:
            return 'image'
        elif tag == 'use':
            return 'symbol'
        elif href.endswith(('.ttf', '.otf', '.woff', '.woff2')):
            return 'font'
        elif href.endswith('.css'):
            return 'stylesheet'
        elif href.endswith('.js'):
            return 'script'
        else:
            return 'unknown'
    
    def _extract_css_references(self, css_content: str) -> list[ExternalReference]:
        """Extract external references from CSS content.
        
        Args:
            css_content: CSS content string
            
        Returns:
            List of external references
        """
        refs = []
        
        # Find @import statements
        import_pattern = re.compile(r'@import\s+(?:url\()?["\']?([^"\')\s]+)["\']?\)?', re.IGNORECASE)
        for match in import_pattern.finditer(css_content):
            url = match.group(1)
            if self._is_external_reference(url):
                refs.append(ExternalReference(type='stylesheet', url=url))
        
        # Find url() references
        url_pattern = re.compile(r'url\(["\']?([^"\')\s]+)["\']?\)', re.IGNORECASE)
        for match in url_pattern.finditer(css_content):
            url = match.group(1)
            if self._is_external_reference(url):
                ref_type = 'font' if url.endswith(('.ttf', '.otf', '.woff', '.woff2')) else 'image'
                refs.append(ExternalReference(type=ref_type, url=url))
        
        return refs
    
    def _extract_styles(self, root: Element) -> Optional[StyleSheet]:
        """Extract stylesheet information from SVG document.
        
        Args:
            root: SVG root element
            
        Returns:
            StyleSheet instance or None
        """
        inline_styles = {}
        css_rules = []
        external_stylesheets = []
        
        # Extract inline styles
        for elem in root.iter():
            elem_id = elem.get('id')
            style = elem.get('style')
            if elem_id and style:
                inline_styles[elem_id] = style
        
        # Extract style elements
        for elem in root.iter():
            # Safely handle elem.tag which might not be a string
            tag_name = str(elem.tag) if elem.tag is not None else ''
            if tag_name.endswith('style') or tag_name == 'style':
                if elem.text:
                    css_rules.append(elem.text.strip())
        
        # External stylesheets are already collected in external_references
        
        if inline_styles or css_rules or external_stylesheets:
            return StyleSheet(
                inline_styles=inline_styles,
                css_rules=css_rules,
                external_stylesheets=external_stylesheets
            )
        
        return None
    
    def _create_metadata(self, root: Element, source_file: Optional[Path], 
                        file_size: Optional[int], parse_time: float) -> DocumentMetadata:
        """Create document metadata.
        
        Args:
            root: SVG root element
            source_file: Source file path
            file_size: File size in bytes
            parse_time: Parse time in seconds
            
        Returns:
            DocumentMetadata instance
        """
        # Extract metadata from SVG
        title_elem = root.find('.//{http://www.w3.org/2000/svg}title')
        title = title_elem.text if title_elem is not None else None
        
        desc_elem = root.find('.//{http://www.w3.org/2000/svg}desc')
        description = desc_elem.text if desc_elem is not None else None
        
        # Extract version
        version = root.get('version', '1.1')
        
        return DocumentMetadata(
            title=title,
            description=description,
            svg_version=version,
            source_file=source_file,
            file_size=file_size,
            parse_time=parse_time
        )
    
    def _validate_structure(self, svg_doc: SVGDocument, result: ValidationResult) -> None:
        """Validate basic SVG structure.
        
        Args:
            svg_doc: SVG document to validate
            result: Validation result to update
        """
        if svg_doc.root is None:
            result.add_error("SVG document has no root element")
            return
        
        # Check namespace
        if svg_doc.root.tag != 'svg' and not svg_doc.root.tag.endswith('}svg'):
            result.add_warning("SVG root element should use proper namespace")
    
    def _validate_version(self, svg_doc: SVGDocument, result: ValidationResult) -> None:
        """Validate SVG version.
        
        Args:
            svg_doc: SVG document to validate
            result: Validation result to update
        """
        if not svg_doc.metadata or not svg_doc.metadata.svg_version:
            result.add_warning("SVG version not specified")
            return
        
        version = svg_doc.metadata.svg_version
        match = self.SVG_VERSION_PATTERN.match(version)
        
        if not match:
            result.add_error(f"Invalid SVG version format: {version}")
        else:
            major, minor = map(int, match.groups())
            if major < 1 or (major == 1 and minor < 0):
                result.add_error(f"Unsupported SVG version: {version}")
            elif major > 2:
                result.add_warning(f"Future SVG version may not be fully supported: {version}")
    
    def _validate_dimensions(self, svg_doc: SVGDocument, result: ValidationResult) -> None:
        """Validate SVG dimensions and viewBox.
        
        Args:
            svg_doc: SVG document to validate
            result: Validation result to update
        """
        has_dimensions = svg_doc.dimensions and svg_doc.dimensions.has_dimensions()
        has_viewbox = svg_doc.viewbox is not None
        
        if not has_dimensions and not has_viewbox:
            result.add_warning("SVG has neither dimensions nor viewBox - may cause rendering issues")
        
        if svg_doc.dimensions:
            dims = svg_doc.dimensions
            if dims.width is not None and dims.width <= 0:
                result.add_error("SVG width must be positive")
            if dims.height is not None and dims.height <= 0:
                result.add_error("SVG height must be positive")
    
    def _validate_external_references(self, svg_doc: SVGDocument, result: ValidationResult) -> None:
        """Validate external references.
        
        Args:
            svg_doc: SVG document to validate
            result: Validation result to update
        """
        for ref in svg_doc.external_refs:
            if ref.is_local():
                # Check if local file exists
                try:
                    if svg_doc.metadata and svg_doc.metadata.source_file:
                        base_dir = svg_doc.metadata.source_file.parent
                        ref_path = base_dir / ref.url
                        if not ref_path.exists():
                            result.add_warning(f"External reference not found: {ref.url}")
                except Exception:
                    result.add_warning(f"Cannot validate external reference: {ref.url}")
    
    def _validate_content(self, svg_doc: SVGDocument, result: ValidationResult) -> None:
        """Validate SVG content elements.
        
        Args:
            svg_doc: SVG document to validate
            result: Validation result to update
        """
        # Count elements for basic validation
        element_count = len(list(svg_doc.root.iter()))
        
        if element_count == 1:  # Only root element
            result.add_warning("SVG document appears to be empty")
        elif element_count > 10000:
            result.add_warning("SVG document is very large and may impact performance")
        
        # Check for common issues
        self._check_common_issues(svg_doc.root, result)
    
    def _check_common_issues(self, root: Element, result: ValidationResult) -> None:
        """Check for common SVG issues.
        
        Args:
            root: SVG root element
            result: Validation result to update
        """
        # Check for elements without required attributes
        for elem in root.iter():
            tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
            
            # Check specific element requirements
            if tag == 'use' and not elem.get('href') and not elem.get(f'{{{self.XLINK_NAMESPACE}}}href'):
                result.add_error("'use' element missing href attribute")
            elif tag == 'image' and not elem.get('href') and not elem.get(f'{{{self.XLINK_NAMESPACE}}}href'):
                result.add_error("'image' element missing href attribute")