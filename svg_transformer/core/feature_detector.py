"""SVG feature detection and analysis implementation."""

import re
from typing import Dict, List, Set, Any
from xml.etree.ElementTree import Element

from .interfaces import FeatureDetector, ConfigManager
from ..models.document import SVGDocument
from ..models.results import FeatureSet
from ..exceptions import SVGTransformerError


class SVGFeatureDetector(FeatureDetector):
    """Advanced SVG feature detector with comprehensive analysis."""
    
    # SVG element categories
    BASIC_SHAPES = {
        'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon', 'path'
    }
    
    TEXT_ELEMENTS = {
        'text', 'tspan', 'tref', 'textPath', 'altGlyph', 'altGlyphDef', 'altGlyphItem'
    }
    
    GRADIENT_ELEMENTS = {
        'linearGradient', 'radialGradient', 'meshGradient'
    }
    
    PATTERN_ELEMENTS = {
        'pattern'
    }
    
    FILTER_ELEMENTS = {
        'filter', 'feBlend', 'feColorMatrix', 'feComponentTransfer', 'feComposite',
        'feConvolveMatrix', 'feDiffuseLighting', 'feDisplacementMap', 'feDistantLight',
        'feDropShadow', 'feFlood', 'feFuncA', 'feFuncB', 'feFuncG', 'feFuncR',
        'feGaussianBlur', 'feImage', 'feMerge', 'feMergeNode', 'feMorphology',
        'feOffset', 'fePointLight', 'feSpecularLighting', 'feSpotLight', 'feTile',
        'feTurbulence'
    }
    
    IMAGE_ELEMENTS = {
        'image'
    }
    
    # Advanced CSS properties that affect rendering
    ADVANCED_CSS_PROPERTIES = {
        'mix-blend-mode', 'isolation', 'backdrop-filter', 'clip-path',
        'mask', 'filter', 'opacity', 'transform-origin', 'transform-style'
    }
    
    ANIMATION_ELEMENTS = {
        'animate', 'animateColor', 'animateMotion', 'animateTransform', 'set'
    }
    
    STRUCTURAL_ELEMENTS = {
        'g', 'defs', 'symbol', 'marker', 'clipPath', 'mask', 'switch'
    }
    
    INTERACTIVE_ELEMENTS = {
        'a', 'cursor'
    }
    
    # Transform functions
    TRANSFORM_FUNCTIONS = {
        'matrix', 'translate', 'scale', 'rotate', 'skewX', 'skewY'
    }
    
    # Complexity weights for scoring
    COMPLEXITY_WEIGHTS = {
        'basic_element': 1,
        'text_element': 2,
        'gradient': 5,
        'pattern': 8,
        'filter': 10,
        'animation': 7,
        'transform': 3,
        'mask': 6,
        'clip_path': 4,
        'marker': 3,
        'symbol': 2,
        'use_element': 2,
        'script': 15,
        'external_ref': 5,
        'custom_font': 8,
        'embedded_image': 8,
        'complex_path': 0.1,
        'blend_mode': 5,
        'nesting_depth': 0.5  # per level
    }
    
    def __init__(self, config_manager: ConfigManager):
        """Initialize feature detector with configuration.
        
        Args:
            config_manager: Configuration manager instance
        """
        self.config = config_manager
        self.namespace_prefixes = {
            'svg': 'http://www.w3.org/2000/svg',
            'xlink': 'http://www.w3.org/1999/xlink'
        }
    
    def analyze_features(self, svg_doc: SVGDocument) -> FeatureSet:
        """Analyze SVG document to detect used features.
        
        Args:
            svg_doc: SVG document to analyze
            
        Returns:
            Set of detected features and complexity metrics
        """
        if svg_doc.root is None:
            raise SVGTransformerError("SVG document has no root element")
        
        features = FeatureSet()
        
        # Analyze document structure
        self._analyze_structure(svg_doc, features)
        
        # Analyze elements
        self._analyze_elements(svg_doc.root, features)
        
        # Analyze attributes and styles
        self._analyze_attributes_and_styles(svg_doc.root, features)
        
        # Calculate complexity score
        features.complexity_score = self.calculate_complexity_score(features)
        
        # Update document with features
        svg_doc.features = features
        svg_doc.is_analyzed = True
        
        return features
    
    def calculate_complexity_score(self, features: FeatureSet) -> float:
        """Calculate complexity score based on detected features.
        
        Args:
            features: Detected feature set
            
        Returns:
            Complexity score (0.0 to 1.0)
        """
        score = 0.0
        
        # Basic elements
        if features.basic_shapes:
            score += self.COMPLEXITY_WEIGHTS['basic_element']
        
        # Text elements
        if features.text_elements:
            score += self.COMPLEXITY_WEIGHTS['text_element']
        
        # Gradients
        score += len(features.gradients) * self.COMPLEXITY_WEIGHTS['gradient']
        
        # Patterns
        score += len(features.patterns) * self.COMPLEXITY_WEIGHTS['pattern']
        
        # Filters
        score += len(features.filters) * self.COMPLEXITY_WEIGHTS['filter']
        
        # Animations
        score += len(features.animations) * self.COMPLEXITY_WEIGHTS['animation']
        
        # Transformations
        if features.transformations:
            score += self.COMPLEXITY_WEIGHTS['transform']
        
        # Masks and clipping
        if features.masks:
            score += self.COMPLEXITY_WEIGHTS['mask']
        if features.clipping_paths:
            score += self.COMPLEXITY_WEIGHTS['clip_path']
        
        # Markers and symbols
        if features.markers:
            score += self.COMPLEXITY_WEIGHTS['marker']
        if features.symbols:
            score += self.COMPLEXITY_WEIGHTS['symbol']
        if features.use_elements:
            score += self.COMPLEXITY_WEIGHTS['use_element']
        
        # Scripts
        if features.scripts:
            score += self.COMPLEXITY_WEIGHTS['script']
        
        # External references
        score += len(features.external_refs) * self.COMPLEXITY_WEIGHTS['external_ref']
        
        # Custom fonts
        if features.has_custom_fonts:
            score += self.COMPLEXITY_WEIGHTS['custom_font']
        
        # Nesting depth
        score += features.max_nesting_depth * self.COMPLEXITY_WEIGHTS['nesting_depth']
        
        # Embedded images
        score += len(features.embedded_images) * 3
        
        # Complex paths (performance impact)
        score += features.complex_paths * 0.1
        
        # Blend modes (rendering complexity)
        if features.has_blend_modes:
            score += 5
        
        # Advanced CSS properties
        if features.has_advanced_css:
            score += 3
        
        # Normalize to 0-1 range (assuming max reasonable score of 100)
        normalized_score = min(score / 100.0, 1.0)
        
        return normalized_score
    
    def _analyze_structure(self, svg_doc: SVGDocument, features: FeatureSet) -> None:
        """Analyze document structure and metadata.
        
        Args:
            svg_doc: SVG document to analyze
            features: Feature set to update
        """
        # Check for viewBox
        if svg_doc.viewbox is not None:
            features.has_viewbox = True
        
        # Count elements and calculate nesting depth
        features.element_count = len(list(svg_doc.root.iter()))
        features.max_nesting_depth = self._calculate_max_depth(svg_doc.root)
        
        # Check for custom fonts in external references
        if svg_doc.external_refs:
            for ref in svg_doc.external_refs:
                if ref.type == 'font':
                    features.has_custom_fonts = True
                features.external_refs.append(ref.url)
    
    def _analyze_elements(self, root: Element, features: FeatureSet) -> None:
        """Analyze SVG elements for feature detection.
        
        Args:
            root: Root element to analyze
            features: Feature set to update
        """
        for elem in root.iter():
            tag = self._get_local_tag(elem.tag)
            
            # Basic shapes
            if tag in self.BASIC_SHAPES:
                features.basic_shapes = True
            
            # Text elements
            elif tag in self.TEXT_ELEMENTS:
                features.text_elements = True
            
            # Image elements
            elif tag == 'image':
                features.image_elements += 1
                # Check for embedded images (data URIs)
                href = elem.get('href') or elem.get(f'{{{self.namespace_prefixes["xlink"]}}}href')
                if href and href.startswith('data:'):
                    if href not in features.embedded_images:
                        features.embedded_images.append(href[:100])  # Store first 100 chars
            
            # Path elements (check for complexity)
            elif tag == 'path':
                d_attr = elem.get('d', '')
                if d_attr:
                    features.total_path_length += len(d_attr)
                    if len(d_attr) > 100:  # Consider paths > 100 chars as complex
                        features.complex_paths += 1
            
            # Gradients
            elif tag in self.GRADIENT_ELEMENTS:
                if tag not in features.gradients:
                    features.gradients.append(tag)
            
            # Patterns
            elif tag in self.PATTERN_ELEMENTS:
                if tag not in features.patterns:
                    features.patterns.append(tag)
            
            # Filters
            elif tag in self.FILTER_ELEMENTS:
                if tag not in features.filters:
                    features.filters.append(tag)
            
            # Animations
            elif tag in self.ANIMATION_ELEMENTS:
                if tag not in features.animations:
                    features.animations.append(tag)
            
            # Structural elements
            elif tag == 'mask':
                features.masks = True
            elif tag == 'clipPath':
                features.clipping_paths = True
            elif tag == 'marker':
                features.markers = True
            elif tag == 'symbol':
                features.symbols = True
            elif tag == 'use':
                features.use_elements = True
            elif tag == 'script':
                features.scripts = True
    
    def _analyze_attributes_and_styles(self, root: Element, features: FeatureSet) -> None:
        """Analyze element attributes and styles for features.
        
        Args:
            root: Root element to analyze
            features: Feature set to update
        """
        for elem in root.iter():
            # Check transform attribute
            transform = elem.get('transform')
            if transform:
                features.transformations = True
                self._analyze_transform_functions(transform, features)
            
            # Check style attribute
            style = elem.get('style')
            if style:
                self._analyze_style_properties(style, features)
            
            # Check font-family attribute directly
            font_family = elem.get('font-family')
            if font_family:
                self._analyze_font_family(font_family, features)
            
            # Check for filter references
            filter_attr = elem.get('filter')
            if filter_attr and filter_attr.startswith('url('):
                if 'filter_reference' not in features.filters:
                    features.filters.append('filter_reference')
            
            # Check for gradient/pattern references
            for attr in ['fill', 'stroke']:
                value = elem.get(attr)
                if value and value.startswith('url('):
                    # Could be gradient or pattern reference
                    if 'url_reference' not in features.gradients:
                        features.gradients.append('url_reference')
            
            # Check for mask references
            mask_attr = elem.get('mask')
            if mask_attr and mask_attr.startswith('url('):
                features.masks = True
            
            # Check for clip-path references
            clip_path_attr = elem.get('clip-path')
            if clip_path_attr and clip_path_attr.startswith('url('):
                features.clipping_paths = True
            
            # Check for marker references
            for marker_attr in ['marker-start', 'marker-mid', 'marker-end']:
                marker_value = elem.get(marker_attr)
                if marker_value and marker_value.startswith('url('):
                    features.markers = True
    
    def _analyze_transform_functions(self, transform: str, features: FeatureSet) -> None:
        """Analyze transform functions used.
        
        Args:
            transform: Transform attribute value
            features: Feature set to update
        """
        # Simple regex to find transform functions
        transform_pattern = re.compile(r'(\w+)\s*\([^)]*\)')
        matches = transform_pattern.findall(transform)
        
        for func_name in matches:
            if func_name in self.TRANSFORM_FUNCTIONS:
                # Could track specific transform types if needed
                pass
    
    def _analyze_style_properties(self, style: str, features: FeatureSet) -> None:
        """Analyze CSS style properties for features.
        
        Args:
            style: Style attribute value
            features: Feature set to update
        """
        # Check for filter in styles
        if 'filter:' in style and 'url(' in style:
            if 'style_filter' not in features.filters:
                features.filters.append('style_filter')
        
        # Check for gradient/pattern references in styles
        if ('fill:' in style or 'stroke:' in style) and 'url(' in style:
            if 'style_reference' not in features.gradients:
                features.gradients.append('style_reference')
        
        # Check for transform in styles
        if 'transform:' in style:
            features.transformations = True
        
        # Check for font-family (could indicate custom fonts)
        if 'font-family:' in style:
            # Extract font-family value
            font_families = re.findall(r'font-family:\s*([^;]+)', style)
            for font_family in font_families:
                self._analyze_font_family(font_family, features)
    
    def _analyze_font_family(self, font_family: str, features: FeatureSet) -> None:
        """Analyze font-family value for custom fonts.
        
        Args:
            font_family: Font family value
            features: Feature set to update
        """
        # Clean up the font family string
        font_family = font_family.strip().lower()
        
        # Remove quotes
        font_family = font_family.replace('"', '').replace("'", '')
        
        # Common system fonts that are not custom
        system_fonts = {
            'serif', 'sans-serif', 'monospace', 'cursive', 'fantasy',
            'arial', 'helvetica', 'times', 'courier', 'verdana', 'georgia',
            'trebuchet', 'impact', 'comic sans ms', 'lucida', 'tahoma',
            'times new roman', 'courier new', 'arial black', 'palatino'
        }
        
        # Split by comma to handle font stacks
        fonts = [f.strip() for f in font_family.split(',')]
        
        # Check if any font is not a common system font
        for font in fonts:
            if font not in system_fonts:
                # Additional check: if it contains spaces or special chars, likely custom
                if ' ' in font or len(font) > 20 or any(c in font for c in ['custom', 'font']):
                    features.has_custom_fonts = True
                    break
    
    def _calculate_max_depth(self, element: Element, current_depth: int = 0) -> int:
        """Calculate maximum nesting depth of elements.
        
        Args:
            element: Element to analyze
            current_depth: Current depth level
            
        Returns:
            Maximum depth found
        """
        max_depth = current_depth
        
        for child in element:
            child_depth = self._calculate_max_depth(child, current_depth + 1)
            max_depth = max(max_depth, child_depth)
        
        return max_depth
    
    def _analyze_style_properties(self, style: str, features: FeatureSet) -> None:
        """Analyze CSS style properties for features.
        
        Args:
            style: Style attribute value
            features: Feature set to update
        """
        # Check for filter in styles
        if 'filter:' in style and 'url(' in style:
            if 'style_filter' not in features.filters:
                features.filters.append('style_filter')
        
        # Check for gradient/pattern references in styles
        if ('fill:' in style or 'stroke:' in style) and 'url(' in style:
            if 'style_reference' not in features.gradients:
                features.gradients.append('style_reference')
        
        # Check for transform in styles
        if 'transform:' in style:
            features.transformations = True
        
        # Check for mix-blend-mode (very common in Figma exports)
        if 'mix-blend-mode:' in style:
            features.has_blend_modes = True
            if 'mix_blend_mode' not in features.filters:
                features.filters.append('mix_blend_mode')
        
        # Check for advanced CSS properties common in Figma exports
        advanced_properties = [
            'color-interpolation-filters', 'flood-opacity', 'lighting-color',
            'stop-opacity', 'fill-opacity', 'stroke-opacity', 'opacity'
        ]
        for prop in advanced_properties:
            if f'{prop}:' in style:
                features.has_advanced_css = True
                if 'advanced_css' not in features.filters:
                    features.filters.append('advanced_css')
                break
        
        # Check for font-family (could indicate custom fonts)
        if 'font-family:' in style:
            self._analyze_font_family_from_style(style, features)
    
    def _analyze_font_family_from_style(self, style: str, features: FeatureSet) -> None:
        """Analyze font-family from style attribute.
        
        Args:
            style: Style attribute value
            features: Feature set to update
        """
        # Extract font families from style
        font_families = re.findall(r'font-family:\s*([^;]+)', style)
        for font_family in font_families:
            self._analyze_font_family(font_family, features)
    
    def _analyze_font_family(self, font_family: str, features: FeatureSet) -> None:
        """Analyze font family for custom fonts.
        
        Args:
            font_family: Font family string
            features: Feature set to update
        """
        # Clean up font family string
        font_family = font_family.strip('\'"').lower()
        
        # Common system fonts
        common_fonts = {
            'serif', 'sans-serif', 'monospace', 'cursive', 'fantasy',
            'arial', 'helvetica', 'times', 'courier', 'verdana', 'georgia',
            'trebuchet', 'impact', 'comic sans', 'lucida', 'tahoma'
        }
        
        # If it's not a common system font, might be custom
        if not any(common in font_family for common in common_fonts):
            features.has_custom_fonts = True
    
    def _get_local_tag(self, tag) -> str:
        """Extract local tag name from namespaced tag.
        
        Args:
            tag: Tag name (possibly with namespace) - can be string or other type
            
        Returns:
            Local tag name
        """
        # Convert to string if it's not already (handles Cython functions and other types)
        tag_str = str(tag) if not isinstance(tag, str) else tag
        
        if '}' in tag_str:
            return tag_str.split('}')[1]
        return tag_str
    
    def get_feature_recommendations(self, features: FeatureSet) -> Dict[str, List[str]]:
        """Get recommendations for handling detected features.
        
        Args:
            features: Detected feature set
            
        Returns:
            Dictionary of recommendations by category
        """
        recommendations = {
            'engines': [],
            'preprocessing': [],
            'fallbacks': [],
            'warnings': []
        }
        
        # Engine recommendations
        if features.complexity_score > 0.7:
            recommendations['engines'].append("Use multi-engine approach for high complexity")
        
        if len(features.filters) > 0:
            recommendations['engines'].append("Cairo engine recommended for filter effects")
        
        if features.text_elements and features.has_custom_fonts:
            recommendations['engines'].append("Font embedding required for text accuracy")
        
        if len(features.animations) > 0:
            recommendations['engines'].append("HTML engine required for animation preservation")
        
        # Preprocessing recommendations
        if features.scripts:
            recommendations['preprocessing'].append("JavaScript handling required")
        
        if len(features.external_refs) > 0:
            recommendations['preprocessing'].append("External reference resolution needed")
        
        if features.use_elements:
            recommendations['preprocessing'].append("Symbol resolution and inlining recommended")
        
        # Fallback recommendations
        if len(features.filters) > 5:
            recommendations['fallbacks'].append("Consider filter simplification for compatibility")
        
        if features.masks or features.clipping_paths:
            recommendations['fallbacks'].append("Mask/clip-path fallbacks may be needed")
        
        # Warnings
        if features.complexity_score > 0.8:
            recommendations['warnings'].append("Very high complexity - conversion may be slow")
        
        if features.scripts and not features.animations:
            recommendations['warnings'].append("Scripts detected but no animations - may lose interactivity")
        
        return recommendations