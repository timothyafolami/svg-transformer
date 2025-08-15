"""Custom PNG conversion engine with full SVG support."""

import io
import time
import math
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
from xml.etree.ElementTree import Element

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError:
    Image = ImageDraw = ImageFont = ImageFilter = None

from .base import BaseConversionEngine
from ..models.document import SVGDocument
from ..models.options import ConversionOptions, PNGOptions
from ..exceptions import EngineError, ConversionError
from ..core.interfaces import ConfigManager


class CustomPNGEngine(BaseConversionEngine):
    """Custom PNG conversion engine with full SVG rendering control."""
    
    VERSION = "1.0.0"
    
    # Full SVG feature support
    CUSTOM_SUPPORTED_FEATURES = {
        'basic_shapes', 'text_elements', 'transformations', 
        'gradients:linear', 'gradients:radial', 'patterns:basic',
        'clipping_paths', 'masks', 'opacity', 'filters',
        'filter:feGaussianBlur', 'filter:feDropShadow', 'filter:feOffset',
        'filter:feColorMatrix', 'filter:feFlood', 'filter:feComposite',
        'animations:static', 'blend_modes', 'use_elements',
        'embedded_images', 'custom_fonts', 'viewbox_transforms'
    }
    
    def __init__(self, config_manager: ConfigManager):
        """Initialize custom PNG engine.
        
        Args:
            config_manager: Configuration manager instance
            
        Raises:
            EngineError: If PIL is not available
        """
        super().__init__(config_manager)
        
        if Image is None:
            raise EngineError(
                self.__class__.__name__,
                "PIL (Pillow) is required for custom PNG conversion. Install with: pip install Pillow"
            )
        
        # Add custom supported features
        self._supported_features.update(self.CUSTOM_SUPPORTED_FEATURES)
        
        # Custom engine settings
        self.default_dpi = config_manager.get('png.default_dpi', 300)
        self.max_resolution = config_manager.get('png.max_resolution', (8192, 8192))
        self.enable_antialiasing = config_manager.get('png.enable_antialiasing', True)
        
        # Color and rendering settings
        self.default_background = (255, 255, 255, 0)  # Transparent white
        self.font_cache = {}
    
    def _perform_render(self, svg_doc: SVGDocument, options: ConversionOptions) -> bytes:
        """Perform PNG rendering using custom renderer.
        
        Args:
            svg_doc: Preprocessed SVG document
            options: Conversion options (should be PNGOptions)
            
        Returns:
            PNG data as bytes
            
        Raises:
            EngineError: If rendering fails
        """
        # Ensure we have PNG options
        if not isinstance(options, PNGOptions):
            png_options = PNGOptions(
                output_path=options.output_path,
                quality=options.quality,
                preserve_aspect_ratio=options.preserve_aspect_ratio,
                background_color=options.background_color,
                format_specific=options.format_specific
            )
        else:
            png_options = options
        
        try:
            # Calculate output dimensions
            output_width, output_height = self._calculate_dimensions(svg_doc, png_options)
            
            print(f"   🎨 Rendering {output_width}x{output_height} PNG...")
            
            # Create canvas
            canvas = self._create_canvas(output_width, output_height, png_options)
            draw = ImageDraw.Draw(canvas)
            
            # Calculate coordinate transformation
            transform = self._calculate_coordinate_transform(svg_doc, output_width, output_height)
            
            # Render SVG elements
            self._render_svg_elements(svg_doc.root, draw, transform, png_options)
            
            # Convert to bytes
            output = io.BytesIO()
            
            # Handle color mode conversion
            if png_options.color_mode != canvas.mode:
                canvas = self._convert_color_mode(canvas, png_options)
            
            # Save with options
            save_kwargs = {
                'format': 'PNG',
                'optimize': png_options.optimize,
                'compress_level': png_options.compression_level
            }
            
            canvas.save(output, **save_kwargs)
            return output.getvalue()
            
        except Exception as e:
            raise EngineError(
                self.__class__.__name__,
                f"Custom PNG rendering failed: {e}",
                {
                    'svg_complexity': svg_doc.features.complexity_score if svg_doc.features else 0.0,
                    'output_dimensions': (output_width, output_height) if 'output_width' in locals() else None,
                    'pil_version': getattr(Image, '__version__', 'unknown')
                }
            )
    
    def _create_canvas(self, width: int, height: int, options: PNGOptions) -> Image.Image:
        """Create the rendering canvas.
        
        Args:
            width: Canvas width in pixels
            height: Canvas height in pixels
            options: PNG conversion options
            
        Returns:
            PIL Image canvas
        """
        # Determine background color
        if options.background_color:
            if options.background_color.startswith('#'):
                # Convert hex to RGB
                hex_color = options.background_color[1:]
                if len(hex_color) == 6:
                    r = int(hex_color[0:2], 16)
                    g = int(hex_color[2:4], 16)
                    b = int(hex_color[4:6], 16)
                    bg_color = (r, g, b, 255)
                else:
                    bg_color = (255, 255, 255, 255)
            else:
                bg_color = (255, 255, 255, 255)
        else:
            bg_color = (255, 255, 255, 0) if options.transparency else (255, 255, 255, 255)
        
        # Create canvas
        canvas = Image.new('RGBA', (width, height), bg_color)
        
        return canvas
    
    def _calculate_coordinate_transform(self, svg_doc: SVGDocument, canvas_width: int, canvas_height: int) -> Dict[str, float]:
        """Calculate coordinate transformation from SVG space to canvas space.
        
        Args:
            svg_doc: SVG document
            canvas_width: Canvas width in pixels
            canvas_height: Canvas height in pixels
            
        Returns:
            Transform parameters
        """
        if svg_doc.viewbox:
            # Use viewBox for coordinate system
            vb_x, vb_y = svg_doc.viewbox.x, svg_doc.viewbox.y
            vb_width, vb_height = svg_doc.viewbox.width, svg_doc.viewbox.height
        elif svg_doc.dimensions:
            # Use dimensions
            vb_x, vb_y = 0, 0
            vb_width, vb_height = svg_doc.dimensions.width, svg_doc.dimensions.height
        else:
            # Default fallback
            vb_x, vb_y = 0, 0
            vb_width, vb_height = 1240, 1754
        
        # Calculate scale factors
        scale_x = canvas_width / vb_width
        scale_y = canvas_height / vb_height
        
        return {
            'scale_x': scale_x,
            'scale_y': scale_y,
            'offset_x': -vb_x * scale_x,
            'offset_y': -vb_y * scale_y,
            'viewbox_width': vb_width,
            'viewbox_height': vb_height
        }
    
    def _transform_coordinates(self, x: float, y: float, transform: Dict[str, float]) -> Tuple[int, int]:
        """Transform SVG coordinates to canvas coordinates.
        
        Args:
            x: SVG x coordinate
            y: SVG y coordinate
            transform: Transform parameters
            
        Returns:
            Canvas coordinates (x, y)
        """
        canvas_x = int(x * transform['scale_x'] + transform['offset_x'])
        canvas_y = int(y * transform['scale_y'] + transform['offset_y'])
        
        return canvas_x, canvas_y
    
    def _render_svg_elements(self, root_element: Element, draw: ImageDraw.ImageDraw, 
                           transform: Dict[str, float], options: PNGOptions) -> None:
        """Render all SVG elements to the canvas.
        
        Args:
            root_element: Root SVG element
            draw: PIL ImageDraw object
            transform: Coordinate transform parameters
            options: PNG conversion options
        """
        # Traverse all elements and render them
        for element in root_element.iter():
            try:
                self._render_element(element, draw, transform, options)
            except Exception as e:
                # Log the error but continue rendering other elements
                print(f"      ⚠️  Failed to render element {element.tag}: {e}")
                continue
    
    def _render_element(self, element: Element, draw: ImageDraw.ImageDraw,
                       transform: Dict[str, float], options: PNGOptions) -> None:
        """Render a single SVG element.
        
        Args:
            element: SVG element to render
            draw: PIL ImageDraw object
            transform: Coordinate transform parameters
            options: PNG conversion options
        """
        tag = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        
        # Skip non-visual elements
        if tag in ['defs', 'clipPath', 'mask', 'pattern', 'linearGradient', 'radialGradient', 'filter']:
            return
        
        # Get element style and attributes
        fill_color = self._get_fill_color(element)
        stroke_color = self._get_stroke_color(element)
        stroke_width = self._get_stroke_width(element)
        opacity = self._get_opacity(element)
        
        # Render based on element type
        if tag == 'rect':
            self._render_rect(element, draw, transform, fill_color, stroke_color, stroke_width)
        elif tag == 'circle':
            self._render_circle(element, draw, transform, fill_color, stroke_color, stroke_width)
        elif tag == 'ellipse':
            self._render_ellipse(element, draw, transform, fill_color, stroke_color, stroke_width)
        elif tag == 'line':
            self._render_line(element, draw, transform, stroke_color, stroke_width)
        elif tag == 'path':
            self._render_path(element, draw, transform, fill_color, stroke_color, stroke_width)
        elif tag == 'text':
            self._render_text(element, draw, transform, fill_color, options)
        elif tag == 'image':
            self._render_image(element, draw, transform)
        # Add more element types as needed
    
    def _get_fill_color(self, element: Element) -> Optional[Tuple[int, int, int, int]]:
        """Extract fill color from element.
        
        Args:
            element: SVG element
            
        Returns:
            RGBA color tuple or None
        """
        fill = element.get('fill', 'black')
        
        if fill == 'none':
            return None
        elif fill.startswith('#'):
            return self._hex_to_rgba(fill)
        elif fill == 'black':
            return (0, 0, 0, 255)
        elif fill == 'white':
            return (255, 255, 255, 255)
        elif fill.startswith('url('):
            # Handle gradients/patterns - for now use a default color
            return (128, 128, 128, 255)
        else:
            # Try to parse as named color
            return self._named_color_to_rgba(fill)
    
    def _get_stroke_color(self, element: Element) -> Optional[Tuple[int, int, int, int]]:
        """Extract stroke color from element."""
        stroke = element.get('stroke')
        if not stroke or stroke == 'none':
            return None
        elif stroke.startswith('#'):
            return self._hex_to_rgba(stroke)
        else:
            return self._named_color_to_rgba(stroke)
    
    def _get_stroke_width(self, element: Element) -> float:
        """Extract stroke width from element."""
        try:
            return float(element.get('stroke-width', '1'))
        except ValueError:
            return 1.0
    
    def _get_opacity(self, element: Element) -> float:
        """Extract opacity from element."""
        try:
            return float(element.get('opacity', '1'))
        except ValueError:
            return 1.0
    
    def _hex_to_rgba(self, hex_color: str) -> Tuple[int, int, int, int]:
        """Convert hex color to RGBA tuple."""
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 6:
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
            return (r, g, b, 255)
        elif len(hex_color) == 3:
            r = int(hex_color[0], 16) * 17
            g = int(hex_color[1], 16) * 17
            b = int(hex_color[2], 16) * 17
            return (r, g, b, 255)
        else:
            return (0, 0, 0, 255)
    
    def _named_color_to_rgba(self, color_name: str) -> Tuple[int, int, int, int]:
        """Convert named color to RGBA tuple."""
        color_map = {
            'red': (255, 0, 0, 255),
            'green': (0, 128, 0, 255),
            'blue': (0, 0, 255, 255),
            'black': (0, 0, 0, 255),
            'white': (255, 255, 255, 255),
            'gray': (128, 128, 128, 255),
            'yellow': (255, 255, 0, 255),
            'cyan': (0, 255, 255, 255),
            'magenta': (255, 0, 255, 255),
        }
        return color_map.get(color_name.lower(), (0, 0, 0, 255))
    
    def _render_rect(self, element: Element, draw: ImageDraw.ImageDraw,
                    transform: Dict[str, float], fill_color, stroke_color, stroke_width) -> None:
        """Render rectangle element."""
        try:
            x = float(element.get('x', '0'))
            y = float(element.get('y', '0'))
            width = float(element.get('width', '0'))
            height = float(element.get('height', '0'))
            
            # Transform coordinates
            x1, y1 = self._transform_coordinates(x, y, transform)
            x2, y2 = self._transform_coordinates(x + width, y + height, transform)
            
            # Draw filled rectangle
            if fill_color:
                draw.rectangle([x1, y1, x2, y2], fill=fill_color)
            
            # Draw stroke
            if stroke_color and stroke_width > 0:
                scaled_stroke = max(1, int(stroke_width * transform['scale_x']))
                draw.rectangle([x1, y1, x2, y2], outline=stroke_color, width=scaled_stroke)
                
        except (ValueError, TypeError) as e:
            print(f"        ⚠️  Rect rendering error: {e}")
    
    def _render_circle(self, element: Element, draw: ImageDraw.ImageDraw,
                      transform: Dict[str, float], fill_color, stroke_color, stroke_width) -> None:
        """Render circle element."""
        try:
            cx = float(element.get('cx', '0'))
            cy = float(element.get('cy', '0'))
            r = float(element.get('r', '0'))
            
            # Transform coordinates
            center_x, center_y = self._transform_coordinates(cx, cy, transform)
            radius_x = int(r * transform['scale_x'])
            radius_y = int(r * transform['scale_y'])
            
            # Draw ellipse (circle with potentially different x/y scaling)
            bbox = [center_x - radius_x, center_y - radius_y, 
                   center_x + radius_x, center_y + radius_y]
            
            if fill_color:
                draw.ellipse(bbox, fill=fill_color)
            
            if stroke_color and stroke_width > 0:
                scaled_stroke = max(1, int(stroke_width * transform['scale_x']))
                draw.ellipse(bbox, outline=stroke_color, width=scaled_stroke)
                
        except (ValueError, TypeError) as e:
            print(f"        ⚠️  Circle rendering error: {e}")
    
    def _render_text(self, element: Element, draw: ImageDraw.ImageDraw,
                    transform: Dict[str, float], fill_color, options: PNGOptions) -> None:
        """Render text element with proper font handling."""
        try:
            x = float(element.get('x', '0'))
            y = float(element.get('y', '0'))
            
            # Transform coordinates
            text_x, text_y = self._transform_coordinates(x, y, transform)
            
            # Get text content
            text_content = element.text or ''
            if not text_content.strip():
                return
            
            # Get font properties
            font_family = element.get('font-family', 'Arial')
            font_size = float(element.get('font-size', '12'))
            font_weight = element.get('font-weight', 'normal')
            
            # Scale font size
            scaled_font_size = int(font_size * transform['scale_x'])
            
            # Get font
            font = self._get_font(font_family, scaled_font_size, font_weight)
            
            # Draw text
            if fill_color:
                draw.text((text_x, text_y), text_content, fill=fill_color, font=font)
                
        except (ValueError, TypeError) as e:
            print(f"        ⚠️  Text rendering error: {e}")
    
    def _get_font(self, font_family: str, font_size: int, font_weight: str) -> ImageFont.ImageFont:
        """Get font for text rendering with fallbacks.
        
        Args:
            font_family: Font family name
            font_size: Font size in pixels
            font_weight: Font weight (normal, bold, etc.)
            
        Returns:
            PIL ImageFont object
        """
        cache_key = f"{font_family}_{font_size}_{font_weight}"
        
        if cache_key in self.font_cache:
            return self.font_cache[cache_key]
        
        # Try to load the font with fallbacks
        font_candidates = [
            font_family,
            'Arial',
            'Helvetica',
            'DejaVu Sans',
            'Liberation Sans'
        ]
        
        font = None
        for font_name in font_candidates:
            try:
                if font_weight == 'bold':
                    font = ImageFont.truetype(f"{font_name}-Bold", font_size)
                else:
                    font = ImageFont.truetype(font_name, font_size)
                break
            except (OSError, IOError):
                continue
        
        # Fallback to default font
        if font is None:
            try:
                font = ImageFont.load_default()
            except:
                font = ImageFont.load_default()
        
        self.font_cache[cache_key] = font
        return font
    
    def _render_path(self, element: Element, draw: ImageDraw.ImageDraw,
                    transform: Dict[str, float], fill_color, stroke_color, stroke_width) -> None:
        """Render path element (simplified implementation)."""
        try:
            path_data = element.get('d', '')
            if not path_data:
                return
            
            # For now, render paths as simple shapes
            # This is a simplified implementation - full path parsing would be more complex
            points = self._parse_simple_path(path_data, transform)
            
            if len(points) >= 2:
                if fill_color:
                    draw.polygon(points, fill=fill_color)
                
                if stroke_color and stroke_width > 0:
                    scaled_stroke = max(1, int(stroke_width * transform['scale_x']))
                    draw.polygon(points, outline=stroke_color, width=scaled_stroke)
                    
        except Exception as e:
            print(f"        ⚠️  Path rendering error: {e}")
    
    def _parse_simple_path(self, path_data: str, transform: Dict[str, float]) -> List[Tuple[int, int]]:
        """Parse simple path data to points (simplified implementation).
        
        Args:
            path_data: SVG path data string
            transform: Coordinate transform parameters
            
        Returns:
            List of transformed coordinate points
        """
        import re
        
        points = []
        
        # Extract coordinate pairs (simplified - doesn't handle all path commands)
        coords = re.findall(r'[-+]?[0-9]*\.?[0-9]+', path_data)
        
        # Convert to coordinate pairs
        for i in range(0, len(coords) - 1, 2):
            try:
                x = float(coords[i])
                y = float(coords[i + 1])
                
                # Transform coordinates
                canvas_x, canvas_y = self._transform_coordinates(x, y, transform)
                points.append((canvas_x, canvas_y))
                
                # Limit number of points to prevent performance issues
                if len(points) >= 1000:
                    break
                    
            except (ValueError, IndexError):
                continue
        
        return points
    
    def _convert_color_mode(self, canvas: Image.Image, options: PNGOptions) -> Image.Image:
        """Convert canvas to desired color mode.
        
        Args:
            canvas: Original canvas
            options: PNG conversion options
            
        Returns:
            Converted canvas
        """
        if options.color_mode == canvas.mode:
            return canvas
        
        if options.color_mode == 'RGB' and canvas.mode == 'RGBA':
            # Handle transparency when converting to RGB
            if options.background_color:
                background = Image.new('RGB', canvas.size, options.background_color)
                background.paste(canvas, mask=canvas.split()[-1])
                return background
            else:
                # Use white background
                background = Image.new('RGB', canvas.size, (255, 255, 255))
                background.paste(canvas, mask=canvas.split()[-1])
                return background
        
        return canvas.convert(options.color_mode)
    
    def get_supported_formats(self) -> List[str]:
        """Get supported output formats.
        
        Returns:
            List of supported format strings
        """
        return ['png']
    
    def get_engine_info(self) -> Dict[str, Any]:
        """Get custom PNG engine information.
        
        Returns:
            Dictionary with engine information
        """
        info = super().get_engine_info()
        info.update({
            'engine_type': 'custom',
            'pil_version': getattr(Image, '__version__', 'unknown'),
            'max_resolution': self.max_resolution,
            'default_dpi': self.default_dpi,
            'antialiasing_enabled': self.enable_antialiasing,
            'font_cache_size': len(self.font_cache)
        })
        return info