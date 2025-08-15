"""Options and configuration models for SVG transformation."""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple, Union
from pathlib import Path


@dataclass
class ConversionOptions:
    """Base options for SVG conversion."""
    
    output_path: Optional[Path] = None
    quality: float = 1.0
    preserve_aspect_ratio: bool = True
    background_color: Optional[str] = None
    format_specific: Dict[str, Any] = field(default_factory=dict)
    
    # Processing options
    validate_input: bool = True
    validate_output: bool = False
    enable_fallbacks: bool = True
    strict_mode: bool = False
    
    # Performance options
    use_cache: bool = True
    parallel_processing: bool = False
    memory_limit: Optional[int] = None  # MB
    
    def __post_init__(self):
        """Validate options after initialization."""
        if not 0.0 <= self.quality <= 1.0:
            raise ValueError("Quality must be between 0.0 and 1.0")
        
        if self.memory_limit is not None and self.memory_limit <= 0:
            raise ValueError("Memory limit must be positive")


@dataclass
class PNGOptions(ConversionOptions):
    """Options specific to PNG conversion."""
    
    # Resolution and sizing
    resolution: Optional[Tuple[int, int]] = None  # (width, height) in pixels
    dpi: int = 300
    scale_factor: float = 1.0
    
    # Quality settings
    compression_level: int = 6  # 0-9, higher = smaller file
    optimize: bool = True
    
    # Rendering options
    antialiasing: bool = True
    subpixel_rendering: bool = True
    
    # Color options
    color_mode: str = "RGBA"  # RGBA, RGB, L, P
    transparency: bool = True
    
    def __post_init__(self):
        """Validate PNG-specific options."""
        super().__post_init__()
        
        if self.resolution:
            if len(self.resolution) != 2 or any(x <= 0 for x in self.resolution):
                raise ValueError("Resolution must be (width, height) with positive values")
        
        if not 0 <= self.compression_level <= 9:
            raise ValueError("Compression level must be between 0 and 9")
        
        if self.dpi <= 0:
            raise ValueError("DPI must be positive")
        
        if self.scale_factor <= 0:
            raise ValueError("Scale factor must be positive")
        
        valid_color_modes = {"RGBA", "RGB", "L", "P"}
        if self.color_mode not in valid_color_modes:
            raise ValueError(f"Color mode must be one of: {valid_color_modes}")


@dataclass
class PDFOptions(ConversionOptions):
    """Options specific to PDF conversion."""
    
    # Page settings
    page_size: Union[str, Tuple[float, float]] = "A4"  # Standard size or (width, height) in points
    page_orientation: str = "portrait"  # portrait, landscape
    margins: Tuple[float, float, float, float] = (72, 72, 72, 72)  # top, right, bottom, left in points
    fit_to_page: bool = True  # Scale SVG to fit page size
    
    # Vector preservation
    preserve_vectors: bool = True
    embed_fonts: bool = True
    subset_fonts: bool = True
    
    # Text handling
    preserve_text_selection: bool = True
    preserve_text_search: bool = True
    text_as_paths: bool = False  # Convert text to paths for perfect rendering
    
    # Quality settings
    image_compression: str = "auto"  # auto, jpeg, png, lossless
    image_quality: int = 85  # 1-100 for JPEG compression
    
    # PDF metadata
    title: Optional[str] = None
    author: Optional[str] = None
    subject: Optional[str] = None
    keywords: Optional[str] = None
    creator: str = "SVG Transformer"
    
    def __post_init__(self):
        """Validate PDF-specific options."""
        super().__post_init__()
        
        # Validate page size
        if isinstance(self.page_size, str):
            valid_sizes = {"A4", "A3", "A5", "Letter", "Legal", "Tabloid", "custom"}
            if self.page_size not in valid_sizes:
                raise ValueError(f"Page size must be one of: {valid_sizes} or (width, height)")
        elif isinstance(self.page_size, (tuple, list)):
            if len(self.page_size) != 2 or any(x <= 0 for x in self.page_size):
                raise ValueError("Page size tuple must be (width, height) with positive values")
        
        # Validate orientation
        if self.page_orientation not in {"portrait", "landscape"}:
            raise ValueError("Page orientation must be 'portrait' or 'landscape'")
        
        # Validate margins
        if len(self.margins) != 4 or any(x < 0 for x in self.margins):
            raise ValueError("Margins must be (top, right, bottom, left) with non-negative values")
        
        # Validate image settings
        valid_compression = {"auto", "jpeg", "png", "lossless"}
        if self.image_compression not in valid_compression:
            raise ValueError(f"Image compression must be one of: {valid_compression}")
        
        if not 1 <= self.image_quality <= 100:
            raise ValueError("Image quality must be between 1 and 100")


@dataclass
class HTMLOptions(ConversionOptions):
    """Options specific to HTML conversion."""
    
    # SVG embedding
    inline_svg: bool = True  # Embed SVG directly or link to external file
    svg_filename: Optional[str] = None  # Name for external SVG file
    
    # HTML structure
    html_template: Optional[str] = None  # Custom HTML template
    include_doctype: bool = True
    include_viewport: bool = True
    responsive: bool = True
    
    # CSS handling
    inline_css: bool = True  # Embed CSS or link to external file
    css_filename: Optional[str] = None  # Name for external CSS file
    preserve_css_classes: bool = True
    minify_css: bool = False
    
    # JavaScript handling
    preserve_scripts: bool = True
    inline_scripts: bool = True
    script_filename: Optional[str] = None
    
    # Animation handling
    preserve_animations: bool = True
    convert_smil_to_css: bool = True  # Convert SMIL animations to CSS
    
    # Interactivity
    preserve_event_handlers: bool = True
    add_fallback_images: bool = False  # Add PNG fallbacks for older browsers
    
    # Output formatting
    pretty_print: bool = True
    indent_size: int = 2
    
    def __post_init__(self):
        """Validate HTML-specific options."""
        super().__post_init__()
        
        if self.indent_size < 0:
            raise ValueError("Indent size must be non-negative")
        
        if not self.inline_svg and not self.svg_filename:
            raise ValueError("SVG filename required when not inlining SVG")
        
        if not self.inline_css and not self.css_filename:
            raise ValueError("CSS filename required when not inlining CSS")
        
        if not self.inline_scripts and not self.script_filename:
            raise ValueError("Script filename required when not inlining scripts")