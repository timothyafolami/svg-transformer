"""PNG conversion engine using CairoSVG."""

import io
import time
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path

try:
    import cairosvg
except ImportError:
    cairosvg = None

from PIL import Image

from .base import BaseConversionEngine
from ..models.document import SVGDocument
from ..models.options import ConversionOptions, PNGOptions
from ..exceptions import EngineError, ConversionError
from ..core.interfaces import ConfigManager
from ..handlers.filter_handler import FilterHandler


class PNGEngine(BaseConversionEngine):
    """PNG conversion engine using CairoSVG with enhancements."""

    VERSION = "1.0.0"

    # PNG-specific supported features
    PNG_SUPPORTED_FEATURES = {
        "basic_shapes",
        "text_elements",
        "transformations",
        "gradients:linear",
        "gradients:radial",
        "patterns:basic",
        "clipping_paths",
        "masks",
        "opacity",
        "basic_filters",
        "filter:feGaussianBlur",
        "filter:feDropShadow",
        "filter:feOffset",
        "animations:static",  # Static rendering of animated elements
    }

    def __init__(self, config_manager: ConfigManager):
        """Initialize PNG engine.

        Args:
            config_manager: Configuration manager instance

        Raises:
            EngineError: If CairoSVG is not available
        """
        super().__init__(config_manager)

        if cairosvg is None:
            raise EngineError(
                self.__class__.__name__,
                "CairoSVG is required for PNG conversion. Install with: pip install cairosvg",
            )

        # Add PNG-specific supported features
        self._supported_features.update(self.PNG_SUPPORTED_FEATURES)

        # PNG-specific settings
        self.default_dpi = config_manager.get("png.default_dpi", 300)
        self.max_resolution = config_manager.get("png.max_resolution", (8192, 8192))
        self.enable_optimization = config_manager.get("png.enable_optimization", True)

        # Initialize filter handler
        self.filter_handler = FilterHandler()

    def _perform_render(
        self, svg_doc: SVGDocument, options: ConversionOptions
    ) -> bytes:
        """Perform PNG rendering using CairoSVG.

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
                format_specific=options.format_specific,
            )
        else:
            png_options = options

        try:
            # Get SVG content as string
            svg_content = self._prepare_svg_content(svg_doc, png_options)

            # Calculate output dimensions
            output_width, output_height = self._calculate_dimensions(
                svg_doc, png_options
            )

            # Prepare CairoSVG options
            cairo_options = self._prepare_cairo_options(
                png_options, output_width, output_height
            )

            # Render with CairoSVG
            png_data = cairosvg.svg2png(
                bytestring=svg_content.encode("utf-8"), **cairo_options
            )

            # Post-process the PNG if needed
            if self.enable_optimization or png_options.optimize:
                png_data = self._optimize_png(png_data, png_options)

            return png_data

        except Exception as e:
            raise EngineError(
                self.__class__.__name__,
                f"PNG rendering failed: {e}",
                {
                    "svg_complexity": (
                        svg_doc.features.complexity_score if svg_doc.features else 0.0
                    ),
                    "output_dimensions": (
                        (output_width, output_height)
                        if "output_width" in locals()
                        else None
                    ),
                    "cairo_version": getattr(cairosvg, "__version__", "unknown"),
                },
            )

    def _prepare_svg_content(self, svg_doc: SVGDocument, options: PNGOptions) -> str:
        """Prepare SVG content for CairoSVG rendering.

        Args:
            svg_doc: SVG document
            options: PNG conversion options

        Returns:
            SVG content as string
        """
        import xml.etree.ElementTree as ET

        # Get SVG content as string using the document's method
        try:
            svg_string = svg_doc.to_string()
            root_copy = ET.fromstring(svg_string)
        except Exception as e:
            # Fallback: try to work with the root element directly
            try:
                # Convert lxml element to ElementTree if needed
                if hasattr(svg_doc.root, "getroot"):
                    # This is an lxml document
                    from lxml import etree

                    svg_string = etree.tostring(
                        svg_doc.root, encoding="unicode", pretty_print=False
                    )
                    root_copy = ET.fromstring(svg_string)
                else:
                    # This should be an ElementTree element
                    root_copy = ET.fromstring(
                        ET.tostring(svg_doc.root, encoding="unicode")
                    )
            except Exception as fallback_error:
                raise EngineError(
                    self.__class__.__name__,
                    f"Failed to prepare SVG content: {e}, fallback failed: {fallback_error}",
                )

        # Fix coordinate system issues that cause element clustering
        self._fix_coordinate_system(root_copy, svg_doc)

        # Apply font fallbacks by traversing the XML tree
        self._apply_font_fallbacks_xml(root_copy)

        # Process and enhance filter effects
        self._process_filter_effects(root_copy, options)

        # Apply background color if specified
        if options.background_color:
            # Add a background rectangle
            background_rect = ET.Element("rect")
            background_rect.set("x", "0")
            background_rect.set("y", "0")
            background_rect.set("width", "100%")
            background_rect.set("height", "100%")
            background_rect.set("fill", options.background_color)

            # Insert at the beginning
            root_copy.insert(0, background_rect)

        # Ensure proper namespace declarations
        if "xmlns" not in root_copy.attrib:
            root_copy.set("xmlns", "http://www.w3.org/2000/svg")

        # Ensure xlink namespace for embedded images
        if "xmlns:xlink" not in root_copy.attrib:
            # Check if we have xlink references
            svg_str = ET.tostring(root_copy, encoding="unicode")
            if "xlink:href" in svg_str:
                root_copy.set("xmlns:xlink", "http://www.w3.org/1999/xlink")

        # Convert back to string
        return ET.tostring(root_copy, encoding="unicode")

    def _apply_font_fallbacks_xml(self, root_element) -> None:
        """Apply font fallbacks by traversing the XML tree safely.

        Args:
            root_element: Root XML element to process
        """
        import xml.etree.ElementTree as ET

        # Define comprehensive font fallback mappings
        font_fallbacks = {
            "Aileron": 'Aileron, "Helvetica Neue", Helvetica, Arial, sans-serif',
            "Montserrat": 'Montserrat, "Helvetica Neue", Helvetica, Arial, sans-serif',
            "Poppins": 'Poppins, "Helvetica Neue", Helvetica, Arial, sans-serif',
            "Urbanist": 'Urbanist, "Helvetica Neue", Helvetica, Arial, sans-serif',
            "Bayshore": 'Bayshore, "Times New Roman", Georgia, Times, serif',
            "Times New Roman": '"Times New Roman", Times, serif',
            "Helvetica": "Helvetica, Arial, sans-serif",
            "Arial": "Arial, Helvetica, sans-serif",
            "Georgia": 'Georgia, "Times New Roman", Times, serif',
        }

        # Traverse all elements in the tree
        for element in root_element.iter():
            # Check font-family attribute
            if "font-family" in element.attrib:
                font_family = element.attrib["font-family"]
                for font_name, fallback in font_fallbacks.items():
                    if font_name in font_family:
                        element.attrib["font-family"] = fallback
                        break

            # Check style attribute for font-family
            if "style" in element.attrib:
                style = element.attrib["style"]
                for font_name, fallback in font_fallbacks.items():
                    if (
                        f"font-family:{font_name}" in style
                        or f"font-family: {font_name}" in style
                    ):
                        # Replace font-family in style
                        import re

                        style = re.sub(
                            rf"font-family:\s*{re.escape(font_name)}([;\s]|$)",
                            f"font-family: {fallback}\\1",
                            style,
                            flags=re.IGNORECASE,
                        )
                        element.attrib["style"] = style
                        break

    def _fix_coordinate_system(self, root_element, svg_doc) -> None:
        """Fix coordinate system issues that cause elements to cluster in center.

        Args:
            root_element: Root XML element to process
            svg_doc: Original SVG document for reference
        """
        import xml.etree.ElementTree as ET

        # The issue is that CairoSVG doesn't properly handle SVGs where elements
        # extend beyond the viewBox. We need to expand the viewBox to encompass
        # all elements to prevent clustering.

        # Find the actual bounds of all elements
        min_x, min_y = float("inf"), float("inf")
        max_x, max_y = float("-inf"), float("-inf")

        # Traverse all elements to find coordinate bounds
        for element in root_element.iter():
            # Check various coordinate attributes
            for attr in ["x", "y", "x1", "y1", "x2", "y2", "cx", "cy"]:
                if attr in element.attrib:
                    try:
                        coord = float(element.attrib[attr])
                        if attr in ["x", "x1", "x2", "cx"]:
                            min_x = min(min_x, coord)
                            max_x = max(max_x, coord)
                        else:  # y coordinates
                            min_y = min(min_y, coord)
                            max_y = max(max_y, coord)
                    except ValueError:
                        continue

            # Check path data for coordinates
            if element.tag.endswith("path") and "d" in element.attrib:
                path_data = element.attrib["d"]
                # Extract coordinates from path data
                import re

                coords = re.findall(r"[-+]?[0-9]*\.?[0-9]+", path_data)
                for i, coord_str in enumerate(coords):
                    try:
                        coord = float(coord_str)
                        if i % 2 == 0:  # x coordinate
                            min_x = min(min_x, coord)
                            max_x = max(max_x, coord)
                        else:  # y coordinate
                            min_y = min(min_y, coord)
                            max_y = max(max_y, coord)
                    except ValueError:
                        continue

        # If we found actual bounds, expand the viewBox to include all elements
        if min_x != float("inf") and max_x != float("-inf"):
            # Add some padding
            padding = 50
            expanded_min_x = min(0, min_x - padding)
            expanded_min_y = min(0, min_y - padding)
            expanded_width = max(
                svg_doc.dimensions.width if svg_doc.dimensions else 1240,
                max_x + padding - expanded_min_x,
            )
            expanded_height = max(
                svg_doc.dimensions.height if svg_doc.dimensions else 1754,
                max_y + padding - expanded_min_y,
            )

            # Set the expanded viewBox
            expanded_viewbox = (
                f"{expanded_min_x} {expanded_min_y} {expanded_width} {expanded_height}"
            )
            root_element.set("viewBox", expanded_viewbox)

            print(f"   🔧 Expanded viewBox: {expanded_viewbox}")
            print(
                f"      Original bounds: x({min_x:.1f} to {max_x:.1f}), y({min_y:.1f} to {max_y:.1f})"
            )

        # Ensure proper dimensions are set
        if svg_doc.dimensions:
            root_element.set("width", str(svg_doc.dimensions.width))
            root_element.set("height", str(svg_doc.dimensions.height))

    def _process_filter_effects(self, root_element, options: PNGOptions) -> None:
        """Process and enhance filter effects for better PNG rendering.

        Args:
            root_element: Root XML element to process
            options: PNG conversion options
        """
        import xml.etree.ElementTree as ET

        # Find all filter definitions
        filter_elements = []
        for element in root_element.iter():
            tag_name = element.tag.split("}")[-1] if "}" in element.tag else element.tag
            if tag_name == "filter":
                filter_elements.append(element)

        if not filter_elements:
            return

        print(f"   🎨 Processing {len(filter_elements)} filter effects...")

        # Process each filter
        processed_filters = {}
        for filter_elem in filter_elements:
            filter_id = filter_elem.get("id", "unnamed")

            try:
                # Process filter with handler
                context = {
                    "png_options": options,
                    "dpi": options.dpi,
                    "scale_factor": options.scale_factor,
                }

                filter_result = self.filter_handler.process(filter_elem, context)

                if filter_result.success:
                    processed_filters[filter_id] = filter_result

                    # Apply filter enhancements
                    self._apply_filter_enhancements(
                        filter_elem, filter_result, root_element
                    )

                    print(
                        f"      ✅ Enhanced filter '{filter_id}' ({filter_result.filter_type})"
                    )
                    if filter_result.fallback_used:
                        print(f"         ⚠️  Used fallback rendering")
                else:
                    print(
                        f"      ❌ Failed to process filter '{filter_id}': {filter_result.error_message}"
                    )

                    # Try to apply a basic fallback
                    self._apply_basic_filter_fallback(filter_elem, root_element)

            except Exception as e:
                print(f"      ❌ Error processing filter '{filter_id}': {e}")
                self._apply_basic_filter_fallback(filter_elem, root_element)

        # Update engine statistics
        if hasattr(self, "conversion_stats"):
            self.conversion_stats.setdefault("filters_processed", 0)
            self.conversion_stats["filters_processed"] += len(processed_filters)
            self.conversion_stats.setdefault("filters_enhanced", 0)
            self.conversion_stats["filters_enhanced"] += sum(
                1 for f in processed_filters.values() if not f.fallback_used
            )

    def _apply_filter_enhancements(
        self, filter_element, filter_result, root_element
    ) -> None:
        """Apply enhancements to filter elements for better PNG rendering.

        Args:
            filter_element: Original filter element
            filter_result: Result from filter handler processing
            root_element: Root SVG element
        """
        if not filter_result.processed_data:
            return

        # Get combined filter data
        combined_data = filter_result.processed_data

        if isinstance(combined_data, dict) and "combined_effect" in combined_data:
            combined_effect = combined_data["combined_effect"]

            # If we have CSS-compatible filters, add them as a style attribute
            if "combined_css" in combined_effect:
                css_filter = combined_effect["combined_css"]

                # Find elements that use this filter
                filter_id = filter_element.get("id", "")
                if filter_id:
                    filter_url = f"url(#{filter_id})"

                    for element in root_element.iter():
                        filter_attr = element.get("filter", "")
                        if filter_url in filter_attr:
                            # Add CSS filter as backup/enhancement
                            current_style = element.get("style", "")
                            if current_style and not current_style.endswith(";"):
                                current_style += ";"

                            enhanced_style = f"{current_style}filter: {css_filter};"
                            element.set("style", enhanced_style)

            # Apply specific enhancements for common filter types
            if "primitives" in combined_data:
                for primitive_data in combined_data["primitives"]:
                    self._apply_primitive_enhancement(
                        primitive_data, filter_element, root_element
                    )

    def _apply_primitive_enhancement(
        self, primitive_data: Dict[str, Any], filter_element, root_element
    ) -> None:
        """Apply enhancements for specific filter primitives.

        Args:
            primitive_data: Processed primitive data
            filter_element: Filter element
            root_element: Root SVG element
        """
        if not isinstance(primitive_data, dict):
            return

        # Enhance Gaussian blur with optimized parameters
        if primitive_data.get("filter_type") == "feGaussianBlur":
            std_x = primitive_data.get("std_x", 0)
            std_y = primitive_data.get("std_y", 0)

            # Optimize blur values for PNG rendering
            if std_x > 0 or std_y > 0:
                # Find the blur primitive in the filter
                for child in filter_element:
                    child_tag = (
                        child.tag.split("}")[-1] if "}" in child.tag else child.tag
                    )
                    if child_tag == "feGaussianBlur":
                        # Adjust blur for better PNG rendering at high DPI
                        scale_factor = primitive_data.get("scale_factor", 1.0)
                        adjusted_std = f"{std_x * scale_factor} {std_y * scale_factor}"
                        child.set("stdDeviation", adjusted_std)
                        break

        # Enhance drop shadow with better positioning
        elif primitive_data.get("filter_type") == "feDropShadow":
            dx = primitive_data.get("dx", 0)
            dy = primitive_data.get("dy", 0)
            blur = primitive_data.get("blur", 0)

            # Scale shadow offset for high DPI rendering
            if dx != 0 or dy != 0:
                for child in filter_element:
                    child_tag = (
                        child.tag.split("}")[-1] if "}" in child.tag else child.tag
                    )
                    if child_tag == "feDropShadow":
                        scale_factor = primitive_data.get("scale_factor", 1.0)
                        child.set("dx", str(dx * scale_factor))
                        child.set("dy", str(dy * scale_factor))
                        child.set("stdDeviation", str(blur * scale_factor))
                        break

    def _apply_basic_filter_fallback(self, filter_element, root_element) -> None:
        """Apply basic fallback for filters that couldn't be processed.

        Args:
            filter_element: Filter element that failed processing
            root_element: Root SVG element
        """
        filter_id = filter_element.get("id", "")
        if not filter_id:
            return

        # Find elements using this filter and remove the filter reference
        filter_url = f"url(#{filter_id})"

        for element in root_element.iter():
            filter_attr = element.get("filter", "")
            if filter_url in filter_attr:
                # Remove the problematic filter reference
                new_filter = filter_attr.replace(filter_url, "").strip()
                if new_filter:
                    element.set("filter", new_filter)
                else:
                    # Remove the filter attribute entirely
                    if "filter" in element.attrib:
                        del element.attrib["filter"]

                # Add a subtle visual effect as fallback
                current_style = element.get("style", "")
                if "opacity" not in current_style:
                    if current_style and not current_style.endswith(";"):
                        current_style += ";"
                    element.set("style", f"{current_style}opacity: 0.95;")

        print(f"      🔄 Applied basic fallback for filter '{filter_id}'")

    def _calculate_dimensions(
        self, svg_doc: SVGDocument, options: PNGOptions
    ) -> Tuple[int, int]:
        """Calculate output dimensions for PNG.

        Args:
            svg_doc: SVG document
            options: PNG conversion options

        Returns:
            Tuple of (width, height) in pixels
        """
        # If explicit resolution is provided, use it
        if options.resolution:
            width, height = options.resolution

            # Apply scale factor
            width = int(width * options.scale_factor)
            height = int(height * options.scale_factor)

            # Check against maximum resolution
            if width > self.max_resolution[0] or height > self.max_resolution[1]:
                raise ConversionError(
                    f"Requested resolution ({width}x{height}) exceeds maximum "
                    f"allowed resolution ({self.max_resolution[0]}x{self.max_resolution[1]})"
                )

            return width, height

        # Calculate from SVG dimensions and DPI
        if svg_doc.viewbox:
            svg_width = svg_doc.viewbox.width
            svg_height = svg_doc.viewbox.height
        elif svg_doc.dimensions:
            svg_width = svg_doc.dimensions.width
            svg_height = svg_doc.dimensions.height
        else:
            # Default fallback
            svg_width = svg_height = 100

        # Convert to pixels using DPI
        # Assuming SVG dimensions are in points (1/72 inch)
        pixels_per_point = options.dpi / 72.0

        width = round(svg_width * pixels_per_point * options.scale_factor)
        height = round(svg_height * pixels_per_point * options.scale_factor)

        # Ensure minimum size
        width = max(width, 1)
        height = max(height, 1)

        # Check against maximum resolution
        if width > self.max_resolution[0] or height > self.max_resolution[1]:
            # Scale down proportionally
            scale_x = self.max_resolution[0] / width
            scale_y = self.max_resolution[1] / height
            scale = min(scale_x, scale_y)

            width = int(width * scale)
            height = int(height * scale)

        return width, height

    def _prepare_cairo_options(
        self, options: PNGOptions, width: int, height: int
    ) -> Dict[str, Any]:
        """Prepare options for CairoSVG.

        Args:
            options: PNG conversion options
            width: Output width in pixels
            height: Output height in pixels

        Returns:
            Dictionary of CairoSVG options
        """
        cairo_options = {
            "output_width": width,
            "output_height": height,
        }

        # Add DPI if supported (check more safely for mocked objects)
        try:
            if hasattr(cairosvg, "svg2png") and hasattr(cairosvg.svg2png, "__code__"):
                if "dpi" in cairosvg.svg2png.__code__.co_varnames:
                    cairo_options["dpi"] = options.dpi
        except (AttributeError, TypeError):
            # If we can't check the signature (e.g., in tests), just try to add DPI
            cairo_options["dpi"] = options.dpi

        return cairo_options

    def _optimize_png(self, png_data: bytes, options: PNGOptions) -> bytes:
        """Optimize PNG data using PIL.

        Args:
            png_data: Original PNG data
            options: PNG conversion options

        Returns:
            Optimized PNG data
        """
        try:
            # Load PNG with PIL
            image = Image.open(io.BytesIO(png_data))

            # Convert color mode if needed
            if options.color_mode != image.mode:
                if options.color_mode == "RGB" and image.mode == "RGBA":
                    # Handle transparency when converting to RGB
                    if options.background_color:
                        # Create background
                        background = Image.new(
                            "RGB", image.size, options.background_color
                        )
                        background.paste(
                            image, mask=image.split()[-1]
                        )  # Use alpha as mask
                        image = background
                    else:
                        # Use white background
                        background = Image.new("RGB", image.size, (255, 255, 255))
                        background.paste(image, mask=image.split()[-1])
                        image = background
                elif options.color_mode in ["L", "P"]:
                    image = image.convert(options.color_mode)

            # Save with optimization
            output = io.BytesIO()
            save_kwargs = {
                "format": "PNG",
                "optimize": options.optimize,
                "compress_level": options.compression_level,
            }

            # Handle transparency
            if not options.transparency and image.mode in ["RGBA", "LA"]:
                # Remove alpha channel
                if options.background_color:
                    background = Image.new("RGB", image.size, options.background_color)
                    if image.mode == "RGBA":
                        background.paste(image, mask=image.split()[-1])
                    image = background
                else:
                    image = image.convert("RGB")

            image.save(output, **save_kwargs)
            return output.getvalue()

        except Exception as e:
            # If optimization fails, return original data
            self.conversion_stats.setdefault("optimization_failures", 0)
            self.conversion_stats["optimization_failures"] += 1
            return png_data

    def get_supported_formats(self) -> List[str]:
        """Get supported output formats.

        Returns:
            List of supported format strings
        """
        return ["png"]

    def validate_options(self, options: ConversionOptions) -> bool:
        """Validate PNG-specific options.

        Args:
            options: Options to validate

        Returns:
            True if options are valid

        Raises:
            ConversionError: If options are invalid
        """
        # Call parent validation
        super().validate_options(options)

        # PNG-specific validation
        if isinstance(options, PNGOptions):
            if options.resolution:
                width, height = options.resolution
                if width <= 0 or height <= 0:
                    raise ConversionError(
                        "PNG resolution must have positive dimensions"
                    )

                if width > self.max_resolution[0] or height > self.max_resolution[1]:
                    raise ConversionError(
                        f"PNG resolution ({width}x{height}) exceeds maximum "
                        f"allowed ({self.max_resolution[0]}x{self.max_resolution[1]})"
                    )

            if options.dpi <= 0:
                raise ConversionError("PNG DPI must be positive")

            if options.scale_factor <= 0:
                raise ConversionError("PNG scale factor must be positive")

        return True

    def get_engine_info(self) -> Dict[str, Any]:
        """Get PNG engine information.

        Returns:
            Dictionary with engine information
        """
        info = super().get_engine_info()
        info.update(
            {
                "cairo_version": getattr(cairosvg, "__version__", "unknown"),
                "pil_version": getattr(Image, "__version__", "unknown"),
                "max_resolution": self.max_resolution,
                "default_dpi": self.default_dpi,
                "optimization_enabled": self.enable_optimization,
            }
        )
        return info
