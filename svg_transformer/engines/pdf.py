"""PDF conversion engine using ReportLab."""

import io
import time
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from xml.etree.ElementTree import Element

try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter, A4, legal
    from reportlab.lib.units import inch, cm, mm
    from reportlab.lib.colors import Color, black, white
    from reportlab.graphics import renderPDF
    from reportlab.graphics.shapes import Drawing, Group, Rect, Circle, Line, Polygon
    from reportlab.graphics.shapes import String as RLString
    from reportlab.lib import colors as rl_colors
except ImportError:
    canvas = None
    renderPDF = None

from .base import BaseConversionEngine
from ..models.document import SVGDocument
from ..models.options import ConversionOptions, PDFOptions
from ..exceptions import EngineError, ConversionError
from ..core.interfaces import ConfigManager
from ..handlers.gradient_pattern_handler import GradientPatternHandler


class PDFEngine(BaseConversionEngine):
    """PDF conversion engine using ReportLab with vector preservation."""
    
    VERSION = "1.0.0"
    
    # PDF-specific supported features
    PDF_SUPPORTED_FEATURES = {
        'basic_shapes', 'text_elements', 'transformations', 
        'gradients:linear', 'gradients:radial', 'patterns:basic',
        'clipping_paths', 'opacity', 'paths', 'groups',
        'vector_graphics', 'scalable_text', 'embedded_fonts'
    }
    
    # Standard page sizes mapping
    PAGE_SIZES = {
        'Letter': letter,
        'A4': A4,
        'A3': (841.89, 1190.55),  # A3 size in points
        'A5': (420.94, 595.28),   # A5 size in points
        'Legal': legal,
        'Tabloid': (792, 1224),   # Tabloid size in points
        'custom': None  # Will be calculated from SVG dimensions
    }
    
    def __init__(self, config_manager: ConfigManager):
        """Initialize PDF engine.
        
        Args:
            config_manager: Configuration manager instance
            
        Raises:
            EngineError: If ReportLab is not available
        """
        super().__init__(config_manager)
        
        if canvas is None or renderPDF is None:
            raise EngineError(
                self.__class__.__name__,
                "ReportLab is required for PDF conversion. Install with: pip install reportlab"
            )
        
        # Update supported features
        self._supported_features.update(self.PDF_SUPPORTED_FEATURES)
        
        # Initialize handlers
        self.gradient_handler = GradientPatternHandler()
        
        # PDF-specific settings
        self.default_page_size = config_manager.get('pdf.default_page_size', 'a4')
        self.default_dpi = config_manager.get('pdf.default_dpi', 72)
        self.preserve_aspect_ratio = config_manager.get('pdf.preserve_aspect_ratio', True)
        self.embed_fonts = config_manager.get('pdf.embed_fonts', True)
        
        # Vector quality settings
        self.vector_precision = config_manager.get('pdf.vector_precision', 2)  # decimal places
        self.optimize_paths = config_manager.get('pdf.optimize_paths', True)
        
    def get_supported_formats(self) -> List[str]:
        """Get list of output formats supported by this engine."""
        return ['pdf']
    
    def _perform_render(self, svg_doc: SVGDocument, options: ConversionOptions) -> bytes:
        """Perform the actual PDF rendering.
        
        Args:
            svg_doc: Preprocessed SVG document
            options: Conversion options
            
        Returns:
            Rendered PDF as bytes
        """
        # Extract PDF-specific options
        if isinstance(options, PDFOptions):
            pdf_options = options
        else:
            pdf_options = getattr(options, 'pdf_options', None) or PDFOptions()
        
        # Calculate page dimensions
        page_width, page_height = self._calculate_page_size(svg_doc, pdf_options)
        
        # Create PDF buffer
        buffer = io.BytesIO()
        
        # Create ReportLab canvas
        pdf_canvas = canvas.Canvas(buffer, pagesize=(page_width, page_height))
        
        # Set up coordinate system and scaling
        scale_factor = self._setup_coordinate_system(pdf_canvas, svg_doc, pdf_options)
        
        # Process SVG elements
        self._render_svg_elements(pdf_canvas, svg_doc, scale_factor, pdf_options)
        
        # Finalize PDF
        pdf_canvas.save()
        
        return buffer.getvalue()
    
    def _calculate_page_size(self, svg_doc: SVGDocument, pdf_options: PDFOptions) -> Tuple[float, float]:
        """Calculate PDF page size based on SVG dimensions and options.
        
        Args:
            svg_doc: SVG document
            pdf_options: PDF-specific options
            
        Returns:
            Tuple of (width, height) in points
        """
        # Get SVG dimensions
        svg_width, svg_height = svg_doc.get_effective_dimensions((100, 100))
        
        # Handle page size preference
        if pdf_options.page_size and pdf_options.page_size != 'custom':
            if pdf_options.page_size in self.PAGE_SIZES:
                base_width, base_height = self.PAGE_SIZES[pdf_options.page_size]
                
                if pdf_options.fit_to_page:
                    # Use standard page size
                    return base_width, base_height
                else:
                    # Use SVG dimensions but respect max page size
                    svg_points_width = svg_width * 72 / 96  # Convert px to points
                    svg_points_height = svg_height * 72 / 96
                    
                    return min(svg_points_width, base_width), min(svg_points_height, base_height)
        
        # Custom size based on SVG dimensions
        points_width = svg_width * 72 / 96  # Convert px to points (assuming 96 DPI)
        points_height = svg_height * 72 / 96
        
        # Apply minimum and maximum constraints
        min_size = 72  # 1 inch minimum
        max_size = 72 * 50  # 50 inches maximum
        
        points_width = max(min_size, min(points_width, max_size))
        points_height = max(min_size, min(points_height, max_size))
        
        return points_width, points_height
    
    def _setup_coordinate_system(self, pdf_canvas: canvas.Canvas, svg_doc: SVGDocument, 
                                pdf_options: PDFOptions) -> float:
        """Set up coordinate system and calculate scaling factor.
        
        Args:
            pdf_canvas: ReportLab canvas
            svg_doc: SVG document
            pdf_options: PDF options
            
        Returns:
            Scale factor for SVG to PDF coordinate conversion
        """
        # Get page dimensions
        page_width, page_height = pdf_canvas._pagesize
        
        # Get SVG dimensions
        svg_width, svg_height = svg_doc.get_effective_dimensions((100, 100))
        
        # Calculate scale factor
        if pdf_options.fit_to_page:
            # Scale to fit page while preserving aspect ratio
            scale_x = page_width / svg_width
            scale_y = page_height / svg_height
            
            if self.preserve_aspect_ratio:
                scale_factor = min(scale_x, scale_y)
            else:
                # Use average scale (may distort)
                scale_factor = (scale_x + scale_y) / 2
        else:
            # Use 1:1 scaling (72 DPI)
            scale_factor = 72 / 96  # Convert from 96 DPI to 72 DPI
        
        # Set up coordinate system (SVG uses top-left origin, PDF uses bottom-left)
        pdf_canvas.translate(0, page_height)
        pdf_canvas.scale(scale_factor, -scale_factor)  # Flip Y-axis
        
        return scale_factor
    
    def _render_svg_elements(self, pdf_canvas: canvas.Canvas, svg_doc: SVGDocument, 
                           scale_factor: float, pdf_options: PDFOptions) -> None:
        """Render SVG elements to PDF canvas.
        
        Args:
            pdf_canvas: ReportLab canvas
            svg_doc: SVG document
            scale_factor: Coordinate scaling factor
            pdf_options: PDF options
        """
        if svg_doc.root is None:
            return
        
        # Process all child elements
        for element in svg_doc.root:
            self._render_element(pdf_canvas, element, scale_factor, pdf_options)
    
    def _render_element(self, pdf_canvas: canvas.Canvas, element: Element, 
                       scale_factor: float, pdf_options: PDFOptions) -> None:
        """Render a single SVG element.
        
        Args:
            pdf_canvas: ReportLab canvas
            element: SVG element to render
            scale_factor: Coordinate scaling factor
            pdf_options: PDF options
        """
        tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        
        # Skip defs and metadata elements
        if tag_name in ['defs', 'metadata', 'title', 'desc']:
            return
        
        # Render based on element type
        if tag_name == 'rect':
            self._render_rect(pdf_canvas, element, scale_factor)
        elif tag_name == 'circle':
            self._render_circle(pdf_canvas, element, scale_factor)
        elif tag_name == 'ellipse':
            self._render_ellipse(pdf_canvas, element, scale_factor)
        elif tag_name == 'line':
            self._render_line(pdf_canvas, element, scale_factor)
        elif tag_name == 'polyline':
            self._render_polyline(pdf_canvas, element, scale_factor)
        elif tag_name == 'polygon':
            self._render_polygon(pdf_canvas, element, scale_factor)
        elif tag_name == 'path':
            self._render_path(pdf_canvas, element, scale_factor)
        elif tag_name == 'text':
            self._render_text(pdf_canvas, element, scale_factor)
        elif tag_name == 'g':
            self._render_group(pdf_canvas, element, scale_factor, pdf_options)
        
        # Recursively render child elements
        for child in element:
            self._render_element(pdf_canvas, child, scale_factor, pdf_options)
    
    def _render_rect(self, pdf_canvas: canvas.Canvas, element: Element, scale_factor: float) -> None:
        """Render SVG rect element."""
        x = float(element.get('x', '0'))
        y = float(element.get('y', '0'))
        width = float(element.get('width', '0'))
        height = float(element.get('height', '0'))
        
        # Handle rounded corners
        rx = float(element.get('rx', '0'))
        ry = float(element.get('ry', '0'))
        
        # Apply styling
        fill_color, stroke_color, stroke_width = self._parse_styling(element)
        
        if fill_color:
            pdf_canvas.setFillColor(fill_color)
        if stroke_color:
            pdf_canvas.setStrokeColor(stroke_color)
            pdf_canvas.setLineWidth(stroke_width)
        
        # Draw rectangle
        if rx > 0 or ry > 0:
            # Rounded rectangle
            pdf_canvas.roundRect(x, y, width, height, rx, 
                               fill=fill_color is not None, 
                               stroke=stroke_color is not None)
        else:
            # Regular rectangle
            pdf_canvas.rect(x, y, width, height, 
                          fill=fill_color is not None, 
                          stroke=stroke_color is not None)
    
    def _render_circle(self, pdf_canvas: canvas.Canvas, element: Element, scale_factor: float) -> None:
        """Render SVG circle element."""
        cx = float(element.get('cx', '0'))
        cy = float(element.get('cy', '0'))
        r = float(element.get('r', '0'))
        
        # Apply styling
        fill_color, stroke_color, stroke_width = self._parse_styling(element)
        
        if fill_color:
            pdf_canvas.setFillColor(fill_color)
        if stroke_color:
            pdf_canvas.setStrokeColor(stroke_color)
            pdf_canvas.setLineWidth(stroke_width)
        
        # Draw circle
        pdf_canvas.circle(cx, cy, r, 
                         fill=fill_color is not None, 
                         stroke=stroke_color is not None)
    
    def _render_ellipse(self, pdf_canvas: canvas.Canvas, element: Element, scale_factor: float) -> None:
        """Render SVG ellipse element."""
        cx = float(element.get('cx', '0'))
        cy = float(element.get('cy', '0'))
        rx = float(element.get('rx', '0'))
        ry = float(element.get('ry', '0'))
        
        # Apply styling
        fill_color, stroke_color, stroke_width = self._parse_styling(element)
        
        if fill_color:
            pdf_canvas.setFillColor(fill_color)
        if stroke_color:
            pdf_canvas.setStrokeColor(stroke_color)
            pdf_canvas.setLineWidth(stroke_width)
        
        # Draw ellipse
        pdf_canvas.ellipse(cx - rx, cy - ry, cx + rx, cy + ry,
                          fill=fill_color is not None, 
                          stroke=stroke_color is not None)
    
    def _render_line(self, pdf_canvas: canvas.Canvas, element: Element, scale_factor: float) -> None:
        """Render SVG line element."""
        x1 = float(element.get('x1', '0'))
        y1 = float(element.get('y1', '0'))
        x2 = float(element.get('x2', '0'))
        y2 = float(element.get('y2', '0'))
        
        # Apply styling
        _, stroke_color, stroke_width = self._parse_styling(element)
        
        if stroke_color:
            pdf_canvas.setStrokeColor(stroke_color)
            pdf_canvas.setLineWidth(stroke_width)
        
        # Draw line
        pdf_canvas.line(x1, y1, x2, y2)
    
    def _render_polyline(self, pdf_canvas: canvas.Canvas, element: Element, scale_factor: float) -> None:
        """Render SVG polyline element."""
        points_str = element.get('points', '')
        if not points_str:
            return
        
        points = self._parse_points(points_str)
        if len(points) < 2:
            return
        
        # Apply styling
        fill_color, stroke_color, stroke_width = self._parse_styling(element)
        
        if stroke_color:
            pdf_canvas.setStrokeColor(stroke_color)
            pdf_canvas.setLineWidth(stroke_width)
        
        # Draw polyline
        path = pdf_canvas.beginPath()
        path.moveTo(points[0][0], points[0][1])
        
        for x, y in points[1:]:
            path.lineTo(x, y)
        
        pdf_canvas.drawPath(path, fill=False, stroke=True)
    
    def _render_polygon(self, pdf_canvas: canvas.Canvas, element: Element, scale_factor: float) -> None:
        """Render SVG polygon element."""
        points_str = element.get('points', '')
        if not points_str:
            return
        
        points = self._parse_points(points_str)
        if len(points) < 3:
            return
        
        # Apply styling
        fill_color, stroke_color, stroke_width = self._parse_styling(element)
        
        if fill_color:
            pdf_canvas.setFillColor(fill_color)
        if stroke_color:
            pdf_canvas.setStrokeColor(stroke_color)
            pdf_canvas.setLineWidth(stroke_width)
        
        # Draw polygon
        path = pdf_canvas.beginPath()
        path.moveTo(points[0][0], points[0][1])
        
        for x, y in points[1:]:
            path.lineTo(x, y)
        
        path.close()
        pdf_canvas.drawPath(path, 
                           fill=fill_color is not None, 
                           stroke=stroke_color is not None)
    
    def _render_path(self, pdf_canvas: canvas.Canvas, element: Element, scale_factor: float) -> None:
        """Render SVG path element."""
        d = element.get('d', '')
        if not d:
            return
        
        # Apply styling
        fill_color, stroke_color, stroke_width = self._parse_styling(element)
        
        if fill_color:
            pdf_canvas.setFillColor(fill_color)
        if stroke_color:
            pdf_canvas.setStrokeColor(stroke_color)
            pdf_canvas.setLineWidth(stroke_width)
        
        # Parse and draw path (simplified implementation)
        path = self._parse_path_data(d)
        if path:
            pdf_canvas.drawPath(path, 
                               fill=fill_color is not None, 
                               stroke=stroke_color is not None)
    
    def _render_text(self, pdf_canvas: canvas.Canvas, element: Element, scale_factor: float) -> None:
        """Render SVG text element."""
        x = float(element.get('x', '0'))
        y = float(element.get('y', '0'))
        text_content = element.text or ''
        
        # Apply text styling
        font_family = element.get('font-family', 'Helvetica')
        font_size = float(element.get('font-size', '12'))
        
        # Map SVG fonts to ReportLab fonts
        rl_font = self._map_font_family(font_family)
        
        # Apply styling
        fill_color, _, _ = self._parse_styling(element)
        text_color = fill_color or black
        
        pdf_canvas.setFont(rl_font, font_size)
        pdf_canvas.setFillColor(text_color)
        
        # Draw text
        pdf_canvas.drawString(x, y, text_content)
    
    def _render_group(self, pdf_canvas: canvas.Canvas, element: Element, 
                     scale_factor: float, pdf_options: PDFOptions) -> None:
        """Render SVG group element."""
        # Save graphics state
        pdf_canvas.saveState()
        
        # Apply group transforms if any
        transform = element.get('transform', '')
        if transform:
            self._apply_transform(pdf_canvas, transform)
        
        # Render child elements
        for child in element:
            self._render_element(pdf_canvas, child, scale_factor, pdf_options)
        
        # Restore graphics state
        pdf_canvas.restoreState()
    
    def _parse_styling(self, element: Element) -> Tuple[Optional[Color], Optional[Color], float]:
        """Parse SVG styling attributes.
        
        Args:
            element: SVG element
            
        Returns:
            Tuple of (fill_color, stroke_color, stroke_width)
        """
        # Parse fill
        fill = element.get('fill', 'black')
        fill_color = None
        if fill and fill != 'none':
            fill_color = self._parse_color(fill)
        
        # Parse stroke
        stroke = element.get('stroke', 'none')
        stroke_color = None
        if stroke and stroke != 'none':
            stroke_color = self._parse_color(stroke)
        
        # Parse stroke width
        stroke_width = float(element.get('stroke-width', '1'))
        
        return fill_color, stroke_color, stroke_width
    
    def _parse_color(self, color_str: str) -> Optional[Color]:
        """Parse SVG color string to ReportLab Color.
        
        Args:
            color_str: SVG color string
            
        Returns:
            ReportLab Color object or None
        """
        if not color_str or color_str == 'none':
            return None
        
        color_str = color_str.strip().lower()
        
        # Handle hex colors
        if color_str.startswith('#'):
            hex_color = color_str[1:]
            if len(hex_color) == 3:
                hex_color = ''.join([c*2 for c in hex_color])
            if len(hex_color) == 6:
                r = int(hex_color[0:2], 16) / 255.0
                g = int(hex_color[2:4], 16) / 255.0
                b = int(hex_color[4:6], 16) / 255.0
                return Color(r, g, b)
        
        # Handle rgb() colors
        import re
        rgb_match = re.match(r'rgb\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)', color_str)
        if rgb_match:
            r, g, b = map(int, rgb_match.groups())
            return Color(r/255.0, g/255.0, b/255.0)
        
        # Handle named colors
        named_colors = {
            'black': Color(0, 0, 0), 'white': Color(1, 1, 1), 
            'red': Color(1, 0, 0), 'green': Color(0, 1, 0), 
            'blue': Color(0, 0, 1), 'yellow': Color(1, 1, 0),
            'cyan': Color(0, 1, 1), 'magenta': Color(1, 0, 1),
            'gray': Color(0.5, 0.5, 0.5), 'grey': Color(0.5, 0.5, 0.5),
            'orange': Color(1, 0.65, 0), 'purple': Color(0.5, 0, 0.5)
        }
        
        if color_str in named_colors:
            return named_colors[color_str]
        
        # Default to black
        return Color(0, 0, 0)
    
    def _parse_points(self, points_str: str) -> List[Tuple[float, float]]:
        """Parse SVG points string.
        
        Args:
            points_str: SVG points attribute value
            
        Returns:
            List of (x, y) coordinate tuples
        """
        points = []
        
        # Split by whitespace and commas
        coords = points_str.replace(',', ' ').split()
        
        # Group into pairs
        for i in range(0, len(coords) - 1, 2):
            try:
                x = float(coords[i])
                y = float(coords[i + 1])
                points.append((x, y))
            except (ValueError, IndexError):
                continue
        
        return points
    
    def _parse_path_data(self, path_data: str) -> Optional[Any]:
        """Parse SVG path data (simplified implementation).
        
        Args:
            path_data: SVG path d attribute
            
        Returns:
            ReportLab path object or None
        """
        # This is a simplified path parser
        # A full implementation would handle all SVG path commands
        
        try:
            from reportlab.graphics.shapes import Path
            
            path = Path()
            
            # Simple parsing for basic path commands
            import re
            
            # Extract move and line commands
            commands = re.findall(r'[MLZ][^MLZ]*', path_data.upper())
            
            for cmd in commands:
                cmd = cmd.strip()
                if not cmd:
                    continue
                
                command = cmd[0]
                coords_str = cmd[1:].strip()
                
                if command == 'M':  # Move to
                    coords = coords_str.replace(',', ' ').split()
                    if len(coords) >= 2:
                        x, y = float(coords[0]), float(coords[1])
                        path.moveTo(x, y)
                
                elif command == 'L':  # Line to
                    coords = coords_str.replace(',', ' ').split()
                    if len(coords) >= 2:
                        x, y = float(coords[0]), float(coords[1])
                        path.lineTo(x, y)
                
                elif command == 'Z':  # Close path
                    path.closePath()
            
            return path
            
        except Exception:
            # Fallback: return None for complex paths
            return None
    
    def _map_font_family(self, font_family: str) -> str:
        """Map SVG font family to ReportLab font.
        
        Args:
            font_family: SVG font-family value
            
        Returns:
            ReportLab font name
        """
        font_family = font_family.lower()
        
        # Map common font families
        font_mapping = {
            'serif': 'Times-Roman',
            'sans-serif': 'Helvetica',
            'monospace': 'Courier',
            'times': 'Times-Roman',
            'helvetica': 'Helvetica',
            'arial': 'Helvetica',
            'courier': 'Courier',
            'georgia': 'Times-Roman',
            'verdana': 'Helvetica'
        }
        
        # Check for exact matches first, then partial matches
        if font_family in font_mapping:
            return font_mapping[font_family]
        
        # Check for partial matches (but avoid conflicts like serif vs sans-serif)
        for svg_font, rl_font in font_mapping.items():
            if svg_font in font_family and svg_font != 'serif':
                return rl_font
        
        # Special case for serif (check it's not sans-serif)
        if 'serif' in font_family and 'sans-serif' not in font_family:
            return 'Times-Roman'
        
        # Default to Helvetica
        return 'Helvetica'
    
    def _apply_transform(self, pdf_canvas: canvas.Canvas, transform: str) -> None:
        """Apply SVG transform to PDF canvas.
        
        Args:
            pdf_canvas: ReportLab canvas
            transform: SVG transform attribute
        """
        # Simplified transform parsing
        import re
        
        # Parse translate
        translate_match = re.search(r'translate\s*\(\s*([^)]+)\)', transform)
        if translate_match:
            coords = translate_match.group(1).replace(',', ' ').split()
            if len(coords) >= 2:
                tx, ty = float(coords[0]), float(coords[1])
                pdf_canvas.translate(tx, ty)
            elif len(coords) == 1:
                tx = float(coords[0])
                pdf_canvas.translate(tx, 0)
        
        # Parse scale
        scale_match = re.search(r'scale\s*\(\s*([^)]+)\)', transform)
        if scale_match:
            coords = scale_match.group(1).replace(',', ' ').split()
            if len(coords) >= 2:
                sx, sy = float(coords[0]), float(coords[1])
                pdf_canvas.scale(sx, sy)
            elif len(coords) == 1:
                s = float(coords[0])
                pdf_canvas.scale(s, s)
        
        # Parse rotate
        rotate_match = re.search(r'rotate\s*\(\s*([^)]+)\)', transform)
        if rotate_match:
            coords = rotate_match.group(1).replace(',', ' ').split()
            if len(coords) >= 1:
                angle = float(coords[0])
                pdf_canvas.rotate(angle)
    
    def get_feature_support_report(self, svg_doc: SVGDocument) -> Dict[str, Any]:
        """Generate a PDF-specific feature support report.
        
        Args:
            svg_doc: SVG document to analyze
            
        Returns:
            Dictionary with PDF-specific feature support analysis
        """
        base_report = super().get_feature_support_report(svg_doc)
        
        # Add PDF-specific analysis
        pdf_specific = {
            'vector_preservation': True,
            'text_searchability': True,
            'scalability': True,
            'print_quality': 'high',
            'file_size_efficiency': 'good'
        }
        
        # Analyze specific features for PDF suitability
        if svg_doc.features:
            # Check for features that work well in PDF
            if svg_doc.features.basic_shapes:
                pdf_specific['shape_rendering'] = 'excellent'
            
            if svg_doc.features.text_elements:
                pdf_specific['text_rendering'] = 'excellent'
            
            if len(svg_doc.features.gradients) > 0:
                pdf_specific['gradient_support'] = 'good'
            
            if len(svg_doc.features.filters) > 0:
                pdf_specific['filter_support'] = 'limited'
                base_report['warnings'].append('Some filters may not be supported in PDF')
            
            if svg_doc.features.animations:
                pdf_specific['animation_support'] = 'none'
                base_report['warnings'].append('Animations are not supported in PDF - static rendering only')
        
        base_report['pdf_specific'] = pdf_specific
        return base_report
    
    def validate_options(self, options: ConversionOptions) -> bool:
        """Validate PDF-specific conversion options.
        
        Args:
            options: Options to validate
            
        Returns:
            True if options are valid
            
        Raises:
            ConversionError: If options are invalid
        """
        # Call base validation first
        super().validate_options(options)
        
        # Validate PDF-specific options
        if isinstance(options, PDFOptions):
            pdf_opts = options
        else:
            pdf_opts = getattr(options, 'pdf_options', None)
        
        if pdf_opts:
            # Validate page size
            if pdf_opts.page_size and pdf_opts.page_size not in self.PAGE_SIZES:
                raise ConversionError(f"Unsupported page size: {pdf_opts.page_size}")
            
            # Validate image quality
            if not 1 <= pdf_opts.image_quality <= 100:
                raise ConversionError("Image quality must be between 1 and 100")
        
        return True