"""Document models for SVG representation."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from xml.etree.ElementTree import Element
from pathlib import Path

from .results import FeatureSet


@dataclass
class ViewBox:
    """SVG viewBox representation."""
    
    x: float
    y: float
    width: float
    height: float
    
    def __post_init__(self):
        """Validate viewBox values."""
        if self.width <= 0 or self.height <= 0:
            raise ValueError("ViewBox width and height must be positive")
    
    def aspect_ratio(self) -> float:
        """Calculate aspect ratio (width/height)."""
        return self.width / self.height
    
    def to_string(self) -> str:
        """Convert to SVG viewBox string format."""
        return f"{self.x} {self.y} {self.width} {self.height}"
    
    @classmethod
    def from_string(cls, viewbox_str: str) -> 'ViewBox':
        """Create ViewBox from SVG viewBox string.
        
        Args:
            viewbox_str: ViewBox string like "0 0 100 100"
            
        Returns:
            ViewBox instance
            
        Raises:
            ValueError: If string format is invalid
        """
        try:
            values = [float(x) for x in viewbox_str.strip().split()]
            if len(values) != 4:
                raise ValueError("ViewBox must have exactly 4 values")
            return cls(*values)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid viewBox format: {e}")


@dataclass
class Dimensions:
    """SVG dimensions representation."""
    
    width: Optional[float] = None
    height: Optional[float] = None
    units: str = "px"  # px, em, %, pt, pc, cm, mm, in
    
    def has_dimensions(self) -> bool:
        """Check if both width and height are specified."""
        return self.width is not None and self.height is not None
    
    def aspect_ratio(self) -> Optional[float]:
        """Calculate aspect ratio if both dimensions are available."""
        if self.has_dimensions():
            return self.width / self.height
        return None
    
    def to_pixels(self, dpi: float = 96.0) -> Tuple[Optional[float], Optional[float]]:
        """Convert dimensions to pixels.
        
        Args:
            dpi: Dots per inch for conversion
            
        Returns:
            (width_px, height_px) tuple
        """
        def convert_to_px(value: Optional[float]) -> Optional[float]:
            if value is None:
                return None
            
            if self.units == "px":
                return value
            elif self.units == "pt":
                return value * dpi / 72.0
            elif self.units == "pc":
                return value * dpi / 6.0
            elif self.units == "in":
                return value * dpi
            elif self.units == "cm":
                return value * dpi / 2.54
            elif self.units == "mm":
                return value * dpi / 25.4
            else:
                # For em, %, etc. - return as-is (requires context)
                return value
        
        return convert_to_px(self.width), convert_to_px(self.height)


@dataclass
class ExternalReference:
    """External resource reference in SVG."""
    
    type: str  # 'font', 'image', 'stylesheet', 'script'
    url: str
    local_path: Optional[Path] = None
    resolved: bool = False
    content: Optional[bytes] = None
    mime_type: Optional[str] = None
    
    def is_local(self) -> bool:
        """Check if reference is to a local file."""
        return not self.url.startswith(('http://', 'https://', 'ftp://'))
    
    def is_data_uri(self) -> bool:
        """Check if reference is a data URI."""
        return self.url.startswith('data:')


@dataclass
class StyleSheet:
    """CSS stylesheet representation."""
    
    inline_styles: Dict[str, str] = field(default_factory=dict)  # element_id -> style
    css_rules: List[str] = field(default_factory=list)
    external_stylesheets: List[ExternalReference] = field(default_factory=list)
    
    def has_styles(self) -> bool:
        """Check if any styles are present."""
        return bool(self.inline_styles or self.css_rules or self.external_stylesheets)


@dataclass
class DocumentMetadata:
    """SVG document metadata."""
    
    title: Optional[str] = None
    description: Optional[str] = None
    creator: Optional[str] = None
    created_date: Optional[str] = None
    modified_date: Optional[str] = None
    version: Optional[str] = None
    
    # Technical metadata
    svg_version: str = "1.1"
    namespace: str = "http://www.w3.org/2000/svg"
    encoding: str = "UTF-8"
    
    # Processing metadata
    source_file: Optional[Path] = None
    file_size: Optional[int] = None
    parse_time: Optional[float] = None


@dataclass
class SVGDocument:
    """Complete SVG document representation."""
    
    root: Element
    viewbox: Optional[ViewBox] = None
    dimensions: Optional[Dimensions] = None
    features: Optional[FeatureSet] = None
    external_refs: List[ExternalReference] = field(default_factory=list)
    styles: Optional[StyleSheet] = None
    metadata: Optional[DocumentMetadata] = None
    
    # Processing state
    is_parsed: bool = False
    is_validated: bool = False
    is_analyzed: bool = False
    
    def get_effective_dimensions(self, default_size: Tuple[float, float] = (100, 100)) -> Tuple[float, float]:
        """Get effective dimensions, using viewBox if dimensions not specified.
        
        Args:
            default_size: Default size if neither dimensions nor viewBox available
            
        Returns:
            (width, height) tuple
        """
        if self.dimensions and self.dimensions.has_dimensions():
            return self.dimensions.width, self.dimensions.height
        elif self.viewbox:
            return self.viewbox.width, self.viewbox.height
        else:
            return default_size
    
    def get_aspect_ratio(self) -> Optional[float]:
        """Get aspect ratio from dimensions or viewBox."""
        if self.dimensions and self.dimensions.has_dimensions():
            return self.dimensions.aspect_ratio()
        elif self.viewbox:
            return self.viewbox.aspect_ratio()
        return None
    
    def has_external_dependencies(self) -> bool:
        """Check if document has external dependencies."""
        return len(self.external_refs) > 0
    
    def get_complexity_score(self) -> float:
        """Get complexity score from features analysis."""
        if self.features:
            return self.features.complexity_score
        return 0.0
    
    def is_complex(self, threshold: float = 0.5) -> bool:
        """Check if document is considered complex."""
        return self.get_complexity_score() > threshold
    
    def get_feature_summary(self) -> Dict[str, Any]:
        """Get summary of document features."""
        if not self.features:
            return {}
        
        return {
            'basic_shapes': self.features.basic_shapes,
            'text_elements': self.features.text_elements,
            'gradients_count': len(self.features.gradients),
            'patterns_count': len(self.features.patterns),
            'filters_count': len(self.features.filters),
            'animations_count': len(self.features.animations),
            'has_scripts': self.features.scripts,
            'external_refs_count': len(self.features.external_refs),
            'complexity_score': self.features.complexity_score,
            'element_count': self.features.element_count,
            'max_nesting_depth': self.features.max_nesting_depth
        }
    
    def to_string(self) -> str:
        """Convert document back to SVG string."""
        try:
            # Try ElementTree first
            from xml.etree.ElementTree import tostring
            return tostring(self.root, encoding='unicode')
        except Exception:
            # If that fails, try lxml
            try:
                from lxml import etree
                if hasattr(self.root, 'getroot'):
                    return etree.tostring(self.root, encoding='unicode', pretty_print=False)
                else:
                    return etree.tostring(self.root, encoding='unicode', pretty_print=False)
            except Exception:
                # Last resort: return a basic SVG structure
                return f'<svg xmlns="http://www.w3.org/2000/svg">{str(self.root)}</svg>'