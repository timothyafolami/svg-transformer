"""Result models for SVG transformation operations."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pathlib import Path


@dataclass
class ValidationResult:
    """Result of SVG validation operation."""
    
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_error(self, message: str) -> None:
        """Add an error message."""
        self.errors.append(message)
        self.is_valid = False
    
    def add_warning(self, message: str) -> None:
        """Add a warning message."""
        self.warnings.append(message)
    
    def has_issues(self) -> bool:
        """Check if there are any errors or warnings."""
        return len(self.errors) > 0 or len(self.warnings) > 0


@dataclass
class FeatureSet:
    """Set of detected SVG features and complexity metrics."""
    
    basic_shapes: bool = False
    text_elements: bool = False
    gradients: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)
    filters: List[str] = field(default_factory=list)
    animations: List[str] = field(default_factory=list)
    scripts: bool = False
    external_refs: List[str] = field(default_factory=list)
    complexity_score: float = 0.0
    
    # Additional feature categories
    transformations: bool = False
    masks: bool = False
    clipping_paths: bool = False
    markers: bool = False
    symbols: bool = False
    use_elements: bool = False
    
    # Embedded content
    embedded_images: List[str] = field(default_factory=list)  # Data URI images
    image_elements: int = 0  # Count of image elements
    
    # Advanced CSS features
    has_blend_modes: bool = False
    has_advanced_css: bool = False
    
    # Performance indicators
    complex_paths: int = 0  # Number of complex path elements
    total_path_length: int = 0  # Total character count of all paths
    
    # Metadata
    element_count: int = 0
    max_nesting_depth: int = 0
    has_viewbox: bool = False
    has_custom_fonts: bool = False
    
    def get_all_features(self) -> List[str]:
        """Get list of all detected features."""
        features = []
        
        if self.basic_shapes:
            features.append("basic_shapes")
        if self.text_elements:
            features.append("text_elements")
        if self.transformations:
            features.append("transformations")
        if self.masks:
            features.append("masks")
        if self.clipping_paths:
            features.append("clipping_paths")
        if self.markers:
            features.append("markers")
        if self.symbols:
            features.append("symbols")
        if self.use_elements:
            features.append("use_elements")
        if self.scripts:
            features.append("scripts")
        if self.has_custom_fonts:
            features.append("custom_fonts")
        if self.has_blend_modes:
            features.append("blend_modes")
        if self.has_advanced_css:
            features.append("advanced_css")
        
        features.extend([f"gradient:{g}" for g in self.gradients])
        features.extend([f"pattern:{p}" for p in self.patterns])
        features.extend([f"filter:{f}" for f in self.filters])
        features.extend([f"animation:{a}" for a in self.animations])
        features.extend([f"external_ref:{r}" for r in self.external_refs])
        features.extend([f"embedded_image:{img[:20]}..." for img in self.embedded_images])
        
        if self.image_elements > 0:
            features.append(f"image_elements:{self.image_elements}")
        if self.complex_paths > 0:
            features.append(f"complex_paths:{self.complex_paths}")
        
        return features
    
    def is_complex(self, threshold: float = 0.5) -> bool:
        """Check if SVG is considered complex based on threshold."""
        return self.complexity_score > threshold


@dataclass
class ConversionResult:
    """Result of SVG conversion operation."""
    
    success: bool
    output_data: bytes
    format: str
    output_path: Optional[Path] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    processing_time: Optional[float] = None
    
    # Quality metrics
    features_preserved: List[str] = field(default_factory=list)
    features_degraded: List[str] = field(default_factory=list)
    features_lost: List[str] = field(default_factory=list)
    
    def add_warning(self, message: str) -> None:
        """Add a warning message."""
        self.warnings.append(message)
    
    def get_output_size(self) -> int:
        """Get size of output data in bytes."""
        return len(self.output_data)
    
    def save_to_file(self, path: Optional[Path] = None) -> Path:
        """Save output data to file.
        
        Args:
            path: Optional output path, uses result's output_path if not provided
            
        Returns:
            Path where file was saved
            
        Raises:
            ValueError: If no path is provided and result has no output_path
            IOError: If file writing fails
        """
        output_path = path or self.output_path
        if not output_path:
            raise ValueError("No output path specified")
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'wb') as f:
            f.write(self.output_data)
        
        return output_path


@dataclass
class FilterResult:
    """Result of filter processing operation."""
    
    success: bool
    filter_type: str
    processed_data: Any = None
    fallback_used: bool = False
    error_message: Optional[str] = None


@dataclass
class GradientResult:
    """Result of gradient processing operation."""
    
    success: bool
    gradient_type: str  # 'linear' or 'radial'
    processed_data: Any = None
    stops_count: int = 0
    fallback_used: bool = False
    error_message: Optional[str] = None


@dataclass
class PatternResult:
    """Result of pattern processing operation."""
    
    success: bool
    pattern_type: str
    processed_data: Any = None
    has_transforms: bool = False
    fallback_used: bool = False
    error_message: Optional[str] = None


@dataclass
class PerformanceMetrics:
    """Performance metrics for conversion operations."""
    
    total_time: float
    parse_time: float
    conversion_time: float
    validation_time: float
    memory_peak: Optional[int] = None  # bytes
    memory_average: Optional[int] = None  # bytes
    
    # File metrics
    input_size: int = 0  # bytes
    output_size: int = 0  # bytes
    compression_ratio: Optional[float] = None
    
    def calculate_compression_ratio(self) -> float:
        """Calculate compression ratio (output/input)."""
        if self.input_size > 0:
            self.compression_ratio = self.output_size / self.input_size
        else:
            self.compression_ratio = 0.0
        return self.compression_ratio