"""Tests for PDF conversion engine."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import io

from svg_transformer.engines.pdf import PDFEngine
from svg_transformer.models.document import SVGDocument
from svg_transformer.models.options import ConversionOptions, PDFOptions
from svg_transformer.models.results import FeatureSet
from svg_transformer.exceptions import EngineError, ConversionError


class TestPDFEngine:
    """Test cases for PDFEngine."""

    @pytest.fixture
    def config_manager(self):
        """Create a mock configuration manager."""
        config = Mock()
        config.get = Mock(
            side_effect=lambda key, default=None: {
                "pdf.default_page_size": "a4",
                "pdf.default_dpi": 72,
                "pdf.preserve_aspect_ratio": True,
                "pdf.embed_fonts": True,
                "pdf.vector_precision": 2,
                "pdf.optimize_paths": True,
                "performance.max_processing_time": 300,
                "performance.memory_limit_mb": 1024,
                "fallback.enabled": True,
                "validation.strict_mode": False,
            }.get(key, default)
        )
        return config

    @pytest.fixture
    def pdf_engine(self, config_manager):
        """Create a PDFEngine instance."""
        with patch("svg_transformer.engines.pdf.canvas"):
            return PDFEngine(config_manager)

    @pytest.fixture
    def sample_svg_doc(self):
        """Create a sample SVG document."""
        from xml.etree.ElementTree import Element
        from svg_transformer.models.document import Dimensions

        root = Element("svg")
        root.set("width", "200")
        root.set("height", "100")
        root.set("viewBox", "0 0 200 100")

        # Add a simple rectangle
        rect = Element("rect")
        rect.set("x", "10")
        rect.set("y", "10")
        rect.set("width", "180")
        rect.set("height", "80")
        rect.set("fill", "#ff0000")
        root.append(rect)

        doc = SVGDocument(root=root)
        doc.dimensions = Dimensions(width=200, height=100)
        doc.is_parsed = True
        doc.features = FeatureSet(basic_shapes=True, element_count=2)

        return doc

    @pytest.fixture
    def sample_options(self):
        """Create sample conversion options."""
        return PDFOptions(page_size="A4", fit_to_page=True, preserve_vectors=True)

    def test_engine_initialization(self, config_manager):
        """Test PDF engine initialization."""
        with patch("svg_transformer.engines.pdf.canvas"):
            engine = PDFEngine(config_manager)

            assert engine.VERSION == "1.0.0"
            assert "pdf" in engine.get_supported_formats()
            assert engine.supports_feature("basic_shapes")
            assert engine.supports_feature("vector_graphics")

    def test_initialization_without_reportlab(self, config_manager):
        """Test initialization fails without ReportLab."""
        with patch("svg_transformer.engines.pdf.canvas", None):
            with pytest.raises(EngineError) as exc_info:
                PDFEngine(config_manager)

            assert "ReportLab is required" in str(exc_info.value)

    def test_supported_formats(self, pdf_engine):
        """Test supported formats."""
        formats = pdf_engine.get_supported_formats()
        assert formats == ["pdf"]

    def test_feature_support(self, pdf_engine):
        """Test feature support checking."""
        # Test basic features
        assert pdf_engine.supports_feature("basic_shapes")
        assert pdf_engine.supports_feature("text_elements")
        assert pdf_engine.supports_feature("vector_graphics")
        assert pdf_engine.supports_feature("gradients:linear")

        # Test unsupported features
        assert not pdf_engine.supports_feature("animations")
        assert not pdf_engine.supports_feature("scripts")

    def test_page_size_calculation_a4(self, pdf_engine, sample_svg_doc):
        """Test page size calculation for A4."""
        pdf_options = PDFOptions(page_size="A4", fit_to_page=True)

        width, height = pdf_engine._calculate_page_size(sample_svg_doc, pdf_options)

        # A4 size in points (from ReportLab)
        from reportlab.lib.pagesizes import A4

        expected_width, expected_height = A4
        assert abs(width - expected_width) < 0.1  # A4 width
        assert abs(height - expected_height) < 0.1  # A4 height

    def test_page_size_calculation_custom(self, pdf_engine, sample_svg_doc):
        """Test page size calculation for custom size."""
        pdf_options = PDFOptions(page_size="custom", fit_to_page=False)

        width, height = pdf_engine._calculate_page_size(sample_svg_doc, pdf_options)

        # Should be based on SVG dimensions (200x100 px -> points)
        expected_width = 200 * 72 / 96  # Convert px to points
        expected_height = 100 * 72 / 96

        assert abs(width - expected_width) < 0.1
        assert abs(height - expected_height) < 0.1

    def test_coordinate_system_setup(self, pdf_engine, sample_svg_doc):
        """Test coordinate system setup."""
        mock_canvas = Mock()
        mock_canvas._pagesize = (595.28, 841.89)  # A4 size

        pdf_options = PDFOptions(fit_to_page=True)

        scale_factor = pdf_engine._setup_coordinate_system(
            mock_canvas, sample_svg_doc, pdf_options
        )

        # Should have called translate and scale
        mock_canvas.translate.assert_called_once()
        mock_canvas.scale.assert_called_once()

        # Scale factor should be reasonable
        assert scale_factor > 0

    def test_color_parsing_hex(self, pdf_engine):
        """Test hex color parsing."""
        color = pdf_engine._parse_color("#ff0000")
        assert color is not None
        assert color.red == 1.0
        assert color.green == 0.0
        assert color.blue == 0.0

    def test_color_parsing_rgb(self, pdf_engine):
        """Test RGB color parsing."""
        color = pdf_engine._parse_color("rgb(255, 128, 0)")
        assert color is not None
        assert color.red == 1.0
        assert abs(color.green - 128 / 255.0) < 0.01
        assert color.blue == 0.0

    def test_color_parsing_named(self, pdf_engine):
        """Test named color parsing."""
        color = pdf_engine._parse_color("red")
        assert color is not None
        assert color.red == 1.0
        assert color.green == 0.0
        assert color.blue == 0.0

    def test_color_parsing_none(self, pdf_engine):
        """Test 'none' color parsing."""
        color = pdf_engine._parse_color("none")
        assert color is None

    def test_points_parsing(self, pdf_engine):
        """Test SVG points parsing."""
        points = pdf_engine._parse_points("10,20 30,40 50,60")
        expected = [(10.0, 20.0), (30.0, 40.0), (50.0, 60.0)]
        assert points == expected

    def test_points_parsing_spaces(self, pdf_engine):
        """Test SVG points parsing with spaces."""
        points = pdf_engine._parse_points("10 20 30 40 50 60")
        expected = [(10.0, 20.0), (30.0, 40.0), (50.0, 60.0)]
        assert points == expected

    def test_font_mapping(self, pdf_engine):
        """Test font family mapping."""
        assert pdf_engine._map_font_family("serif") == "Times-Roman"
        assert pdf_engine._map_font_family("sans-serif") == "Helvetica"
        assert pdf_engine._map_font_family("monospace") == "Courier"
        assert pdf_engine._map_font_family("unknown-font") == "Helvetica"

    def test_styling_parsing(self, pdf_engine):
        """Test SVG styling parsing."""
        from xml.etree.ElementTree import Element

        element = Element("rect")
        element.set("fill", "#ff0000")
        element.set("stroke", "#0000ff")
        element.set("stroke-width", "2")

        fill_color, stroke_color, stroke_width = pdf_engine._parse_styling(element)

        assert fill_color is not None
        assert fill_color.red == 1.0
        assert stroke_color is not None
        assert stroke_color.blue == 1.0
        assert stroke_width == 2.0

    @patch("svg_transformer.engines.pdf.canvas.Canvas")
    def test_render_basic(
        self, mock_canvas_class, pdf_engine, sample_svg_doc, sample_options
    ):
        """Test basic PDF rendering."""
        mock_canvas = Mock()
        mock_canvas._pagesize = (595.28, 841.89)
        mock_canvas_class.return_value = mock_canvas

        # Mock the buffer
        mock_buffer = Mock()
        mock_buffer.getvalue.return_value = b"%PDF-1.4 fake pdf content"

        with patch("io.BytesIO", return_value=mock_buffer):
            result = pdf_engine._perform_render(sample_svg_doc, sample_options)

        assert result == b"%PDF-1.4 fake pdf content"
        mock_canvas.save.assert_called_once()

    def test_validate_options_valid(self, pdf_engine):
        """Test validation of valid options."""
        options = PDFOptions(page_size="A4")

        assert pdf_engine.validate_options(options) is True

    def test_validate_options_invalid_page_size(self, pdf_engine):
        """Test validation of invalid page size."""
        with pytest.raises(ValueError) as exc_info:
            PDFOptions(page_size="invalid_size")

        assert "Page size must be one of" in str(exc_info.value)

    def test_validate_options_invalid_margins(self, pdf_engine):
        """Test validation of invalid margins."""
        with pytest.raises(ValueError) as exc_info:
            PDFOptions(margins=(72, 72, -10, 72))  # Negative margin

        assert "non-negative values" in str(exc_info.value)

    def test_feature_support_report(self, pdf_engine, sample_svg_doc):
        """Test feature support report generation."""
        report = pdf_engine.get_feature_support_report(sample_svg_doc)

        assert "pdf_specific" in report
        assert report["pdf_specific"]["vector_preservation"] is True
        assert report["pdf_specific"]["text_searchability"] is True
        assert report["pdf_specific"]["scalability"] is True

    def test_feature_support_report_with_animations(self, pdf_engine, sample_svg_doc):
        """Test feature support report with animations."""
        # Add animations to features
        sample_svg_doc.features.animations = ["animate"]

        report = pdf_engine.get_feature_support_report(sample_svg_doc)

        assert "Animations are not supported in PDF" in " ".join(report["warnings"])
        assert report["pdf_specific"]["animation_support"] == "none"

    def test_transform_parsing_translate(self, pdf_engine):
        """Test SVG transform parsing - translate."""
        mock_canvas = Mock()

        pdf_engine._apply_transform(mock_canvas, "translate(10, 20)")

        mock_canvas.translate.assert_called_once_with(10.0, 20.0)

    def test_transform_parsing_scale(self, pdf_engine):
        """Test SVG transform parsing - scale."""
        mock_canvas = Mock()

        pdf_engine._apply_transform(mock_canvas, "scale(2, 3)")

        mock_canvas.scale.assert_called_once_with(2.0, 3.0)

    def test_transform_parsing_rotate(self, pdf_engine):
        """Test SVG transform parsing - rotate."""
        mock_canvas = Mock()

        pdf_engine._apply_transform(mock_canvas, "rotate(45)")

        mock_canvas.rotate.assert_called_once_with(45.0)

    def test_render_rect_element(self, pdf_engine):
        """Test rendering of rect element."""
        from xml.etree.ElementTree import Element

        mock_canvas = Mock()

        rect = Element("rect")
        rect.set("x", "10")
        rect.set("y", "20")
        rect.set("width", "100")
        rect.set("height", "50")
        rect.set("fill", "#ff0000")

        pdf_engine._render_rect(mock_canvas, rect, 1.0)

        mock_canvas.setFillColor.assert_called_once()
        mock_canvas.rect.assert_called_once_with(
            10.0, 20.0, 100.0, 50.0, fill=True, stroke=False
        )

    def test_render_circle_element(self, pdf_engine):
        """Test rendering of circle element."""
        from xml.etree.ElementTree import Element

        mock_canvas = Mock()

        circle = Element("circle")
        circle.set("cx", "50")
        circle.set("cy", "60")
        circle.set("r", "25")
        circle.set("fill", "#0000ff")

        pdf_engine._render_circle(mock_canvas, circle, 1.0)

        mock_canvas.setFillColor.assert_called_once()
        mock_canvas.circle.assert_called_once_with(
            50.0, 60.0, 25.0, fill=True, stroke=False
        )

    def test_render_text_element(self, pdf_engine):
        """Test rendering of text element."""
        from xml.etree.ElementTree import Element

        mock_canvas = Mock()

        text = Element("text")
        text.set("x", "10")
        text.set("y", "20")
        text.set("font-size", "14")
        text.text = "Hello World"

        pdf_engine._render_text(mock_canvas, text, 1.0)

        mock_canvas.setFont.assert_called_once()
        mock_canvas.setFillColor.assert_called_once()
        mock_canvas.drawString.assert_called_once_with(10.0, 20.0, "Hello World")

    def test_render_group_element(self, pdf_engine, sample_options):
        """Test rendering of group element."""
        from xml.etree.ElementTree import Element

        mock_canvas = Mock()

        group = Element("g")
        group.set("transform", "translate(10, 20)")

        # Add child element
        rect = Element("rect")
        rect.set("x", "0")
        rect.set("y", "0")
        rect.set("width", "50")
        rect.set("height", "30")
        group.append(rect)

        pdf_engine._render_group(mock_canvas, group, 1.0, sample_options)

        mock_canvas.saveState.assert_called_once()
        mock_canvas.restoreState.assert_called_once()

    def test_engine_info(self, pdf_engine):
        """Test engine information."""
        info = pdf_engine.get_engine_info()

        assert info["name"] == "PDFEngine"
        assert info["version"] == "1.0.0"
        assert "pdf" in info["supported_formats"]
        assert "vector_graphics" in info["supported_features"]

    def test_path_data_parsing_simple(self, pdf_engine):
        """Test simple path data parsing."""
        path_data = "M 10 20 L 30 40 Z"

        with patch("reportlab.graphics.shapes.Path") as mock_path_class:
            mock_path = Mock()
            mock_path_class.return_value = mock_path

            result = pdf_engine._parse_path_data(path_data)

            assert result == mock_path
            mock_path.moveTo.assert_called_with(10.0, 20.0)
            mock_path.lineTo.assert_called_with(30.0, 40.0)
            mock_path.closePath.assert_called_once()

    def test_path_data_parsing_error(self, pdf_engine):
        """Test path data parsing with error."""
        path_data = "invalid path data"

        result = pdf_engine._parse_path_data(path_data)

        # Should return None for invalid path data
        assert result is None
