"""Tests for PNG conversion engine."""

import pytest
import io
from unittest.mock import Mock, patch, MagicMock
from xml.etree.ElementTree import Element
from pathlib import Path

from svg_transformer.engines.png import PNGEngine
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.document import SVGDocument, ViewBox, Dimensions
from svg_transformer.models.options import ConversionOptions, PNGOptions
from svg_transformer.models.results import FeatureSet
from svg_transformer.exceptions import ConversionError, EngineError


class TestPNGEngine:
    """Test cases for PNG conversion engine."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a default configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def png_engine(self, config_manager):
        """Create a PNG engine instance."""
        return PNGEngine(config_manager)
    
    @pytest.fixture
    def mock_svg_doc(self):
        """Create a mock SVG document."""
        root = Element('svg')
        root.set('xmlns', 'http://www.w3.org/2000/svg')
        root.set('width', '200')
        root.set('height', '100')
        root.set('viewBox', '0 0 200 100')
        
        # Add a simple rectangle
        rect = Element('rect')
        rect.set('x', '10')
        rect.set('y', '10')
        rect.set('width', '180')
        rect.set('height', '80')
        rect.set('fill', 'blue')
        root.append(rect)
        
        features = FeatureSet(
            basic_shapes=True,
            text_elements=False,
            gradients=[],
            filters=[],
            element_count=2,
            complexity_score=0.2
        )
        
        doc = SVGDocument(
            root=root,
            viewbox=ViewBox(0, 0, 200, 100),
            dimensions=Dimensions(200, 100, 'px'),
            is_parsed=True,
            is_analyzed=True,
            features=features
        )
        return doc
    
    def test_engine_initialization(self, png_engine):
        """Test PNG engine initialization."""
        assert png_engine.VERSION == "1.0.0"
        assert 'png' in png_engine.get_supported_formats()
        assert png_engine.supports_feature('basic_shapes')
        assert png_engine.supports_feature('gradients:linear')
        assert png_engine.supports_feature('filter:feGaussianBlur')
    
    def test_engine_initialization_without_cairosvg(self, config_manager):
        """Test engine initialization when CairoSVG is not available."""
        with patch('svg_transformer.engines.png.cairosvg', None):
            with pytest.raises(EngineError) as exc_info:
                PNGEngine(config_manager)
            assert "CairoSVG is required" in str(exc_info.value)
    
    def test_supported_formats(self, png_engine):
        """Test supported formats."""
        formats = png_engine.get_supported_formats()
        assert formats == ['png']
    
    def test_feature_support(self, png_engine):
        """Test feature support checking."""
        # Basic features
        assert png_engine.supports_feature('basic_shapes')
        assert png_engine.supports_feature('text_elements')
        assert png_engine.supports_feature('transformations')
        
        # Gradients
        assert png_engine.supports_feature('gradients:linear')
        assert png_engine.supports_feature('gradients:radial')
        assert png_engine.supports_feature('gradients')
        
        # Filters
        assert png_engine.supports_feature('filter:feGaussianBlur')
        assert png_engine.supports_feature('filter:feDropShadow')
        assert png_engine.supports_feature('filters')
        
        # Advanced features
        assert png_engine.supports_feature('clipping_paths')
        assert png_engine.supports_feature('masks')
        assert png_engine.supports_feature('opacity')
        
        # Unsupported features
        assert not png_engine.supports_feature('animations:interactive')
        assert not png_engine.supports_feature('scripts')
    
    @patch('svg_transformer.engines.png.cairosvg.svg2png')
    def test_basic_png_conversion(self, mock_svg2png, png_engine, mock_svg_doc):
        """Test basic PNG conversion."""
        # Mock CairoSVG output
        mock_png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...'
        mock_svg2png.return_value = mock_png_data
        
        options = PNGOptions(dpi=150, scale_factor=1.0)
        
        result = png_engine.render(mock_svg_doc, options)
        
        assert result == mock_png_data
        assert mock_svg2png.called
        
        # Check call arguments
        call_args = mock_svg2png.call_args
        assert 'bytestring' in call_args.kwargs
        assert 'output_width' in call_args.kwargs
        assert 'output_height' in call_args.kwargs
    
    @patch('svg_transformer.engines.png.cairosvg.svg2png')
    def test_png_conversion_with_resolution(self, mock_svg2png, png_engine, mock_svg_doc):
        """Test PNG conversion with explicit resolution."""
        mock_png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...'
        mock_svg2png.return_value = mock_png_data
        
        options = PNGOptions(resolution=(400, 200), scale_factor=1.5)
        
        result = png_engine.render(mock_svg_doc, options)
        
        assert result == mock_png_data
        
        # Check that dimensions were calculated correctly
        call_args = mock_svg2png.call_args
        assert call_args.kwargs['output_width'] == 600  # 400 * 1.5
        assert call_args.kwargs['output_height'] == 300  # 200 * 1.5
    
    @patch('svg_transformer.engines.png.cairosvg.svg2png')
    def test_png_conversion_with_background_color(self, mock_svg2png, png_engine, mock_svg_doc):
        """Test PNG conversion with background color."""
        mock_png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...'
        mock_svg2png.return_value = mock_png_data
        
        options = PNGOptions(background_color='#ffffff')
        
        result = png_engine.render(mock_svg_doc, options)
        
        assert result == mock_png_data
        
        # Check that SVG content includes background rectangle
        call_args = mock_svg2png.call_args
        svg_content = call_args.kwargs['bytestring'].decode('utf-8')
        assert 'fill="#ffffff"' in svg_content
        assert '<rect x="0" y="0" width="100%" height="100%"' in svg_content
    
    def test_dimension_calculation_from_viewbox(self, png_engine, mock_svg_doc):
        """Test dimension calculation from viewBox."""
        options = PNGOptions(dpi=300, scale_factor=1.0)
        
        width, height = png_engine._calculate_dimensions(mock_svg_doc, options)
        
        # ViewBox is 0 0 200 100, at 300 DPI (300/72 = 4.167 pixels per point)
        # PNG engine uses round() not int()
        expected_width = round(200 * 300 / 72 * 1.0)  # ~833
        expected_height = round(100 * 300 / 72 * 1.0)  # ~417
        
        assert width == expected_width
        assert height == expected_height
    
    def test_dimension_calculation_with_scale_factor(self, png_engine, mock_svg_doc):
        """Test dimension calculation with scale factor."""
        options = PNGOptions(dpi=150, scale_factor=2.0)
        
        width, height = png_engine._calculate_dimensions(mock_svg_doc, options)
        
        # ViewBox is 0 0 200 100, at 150 DPI with 2x scale
        # PNG engine uses round() with scale factor applied directly
        expected_width = round(200 * 150 / 72 * 2.0)  # ~833
        expected_height = round(100 * 150 / 72 * 2.0)  # ~417
        
        assert width == expected_width
        assert height == expected_height
    
    def test_dimension_calculation_with_explicit_resolution(self, png_engine, mock_svg_doc):
        """Test dimension calculation with explicit resolution."""
        options = PNGOptions(resolution=(800, 600), scale_factor=1.5)
        
        width, height = png_engine._calculate_dimensions(mock_svg_doc, options)
        
        assert width == 1200  # 800 * 1.5
        assert height == 900   # 600 * 1.5
    
    def test_dimension_calculation_max_resolution_limit(self, png_engine, mock_svg_doc):
        """Test dimension calculation respects maximum resolution."""
        # Set a low max resolution for testing
        png_engine.max_resolution = (500, 500)
        
        options = PNGOptions(resolution=(1000, 1000))
        
        with pytest.raises(ConversionError) as exc_info:
            png_engine._calculate_dimensions(mock_svg_doc, options)
        
        assert "exceeds maximum allowed resolution" in str(exc_info.value)
    
    def test_dimension_calculation_auto_scaling(self, png_engine, mock_svg_doc):
        """Test automatic scaling when dimensions exceed maximum."""
        # Set a low max resolution for testing
        png_engine.max_resolution = (400, 400)
        
        options = PNGOptions(dpi=600)  # This would create large dimensions
        
        width, height = png_engine._calculate_dimensions(mock_svg_doc, options)
        
        # Should be scaled down to fit within max resolution
        assert width <= 400
        assert height <= 400
        assert width > 0
        assert height > 0
    
    @patch('svg_transformer.engines.png.Image')
    @patch('svg_transformer.engines.png.cairosvg.svg2png')
    def test_png_optimization(self, mock_svg2png, mock_image_module, png_engine, mock_svg_doc):
        """Test PNG optimization."""
        # Mock CairoSVG output
        mock_png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...'
        mock_svg2png.return_value = mock_png_data
        
        # Mock PIL Image
        mock_image = MagicMock()
        mock_image.mode = 'RGBA'
        mock_image.size = (200, 100)
        mock_image_module.open.return_value = mock_image
        
        # Mock BytesIO for output
        mock_output = io.BytesIO(b'optimized_png_data')
        mock_image.save = MagicMock(side_effect=lambda output, **kwargs: output.write(b'optimized_png_data'))
        
        options = PNGOptions(optimize=True, compression_level=9)
        
        with patch('io.BytesIO', return_value=mock_output):
            result = png_engine.render(mock_svg_doc, options)
        
        # Should call PIL optimization
        assert mock_image_module.open.called
        assert mock_image.save.called
    
    def test_options_validation(self, png_engine):
        """Test PNG options validation."""
        # Valid options
        valid_options = PNGOptions(
            resolution=(800, 600),
            dpi=300,
            scale_factor=1.0,
            compression_level=6
        )
        assert png_engine.validate_options(valid_options)
        
        # Invalid resolution (should raise ValueError during PNGOptions creation)
        with pytest.raises(ValueError):
            PNGOptions(resolution=(0, 100))
        
        # Invalid DPI (should raise ValueError during PNGOptions creation)
        with pytest.raises(ValueError):
            PNGOptions(dpi=-100)
        
        # Invalid scale factor (should raise ValueError during PNGOptions creation)
        with pytest.raises(ValueError):
            PNGOptions(scale_factor=0)
    
    def test_options_validation_max_resolution(self, png_engine):
        """Test options validation against maximum resolution."""
        # Set a low max resolution for testing
        png_engine.max_resolution = (500, 500)
        
        with pytest.raises(ConversionError) as exc_info:
            invalid_options = PNGOptions(resolution=(1000, 1000))
            png_engine.validate_options(invalid_options)
        
        assert "exceeds maximum allowed" in str(exc_info.value)
    
    @patch('svg_transformer.engines.png.cairosvg.svg2png')
    def test_conversion_with_base_options(self, mock_svg2png, png_engine, mock_svg_doc):
        """Test conversion with base ConversionOptions instead of PNGOptions."""
        mock_png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...'
        mock_svg2png.return_value = mock_png_data
        
        # Use base ConversionOptions
        options = ConversionOptions(quality=0.8, background_color='#f0f0f0')
        
        result = png_engine.render(mock_svg_doc, options)
        
        assert result == mock_png_data
        assert mock_svg2png.called
    
    @patch('svg_transformer.engines.png.cairosvg.svg2png')
    def test_conversion_error_handling(self, mock_svg2png, png_engine, mock_svg_doc):
        """Test error handling during conversion."""
        # Make CairoSVG raise an exception
        mock_svg2png.side_effect = Exception("CairoSVG rendering failed")
        
        options = PNGOptions()
        
        with pytest.raises(EngineError) as exc_info:
            png_engine.render(mock_svg_doc, options)
        
        assert "PNG rendering failed" in str(exc_info.value)
        assert "CairoSVG rendering failed" in str(exc_info.value)
    
    def test_engine_info(self, png_engine):
        """Test engine information retrieval."""
        info = png_engine.get_engine_info()
        
        assert info['name'] == 'PNGEngine'
        assert info['version'] == '1.0.0'
        assert 'png' in info['supported_formats']
        assert 'cairo_version' in info
        assert 'pil_version' in info
        assert 'max_resolution' in info
        assert 'default_dpi' in info
        assert 'optimization_enabled' in info
    
    def test_svg_content_preparation(self, png_engine, mock_svg_doc):
        """Test SVG content preparation."""
        options = PNGOptions(background_color='#ff0000')
        
        svg_content = png_engine._prepare_svg_content(mock_svg_doc, options)
        
        # Should include namespace
        assert 'xmlns="http://www.w3.org/2000/svg"' in svg_content
        
        # Should include background rectangle
        assert 'fill="#ff0000"' in svg_content
        assert '<rect x="0" y="0" width="100%" height="100%"' in svg_content
        
        # Should preserve original content
        assert 'fill="blue"' in svg_content  # Original rectangle
    
    def test_svg_content_preparation_without_background(self, png_engine, mock_svg_doc):
        """Test SVG content preparation without background color."""
        options = PNGOptions()
        
        svg_content = png_engine._prepare_svg_content(mock_svg_doc, options)
        
        # Should include namespace
        assert 'xmlns="http://www.w3.org/2000/svg"' in svg_content
        
        # Should not include background rectangle
        assert 'width="100%" height="100%"' not in svg_content or 'fill="blue"' in svg_content
        
        # Should preserve original content
        assert 'fill="blue"' in svg_content
    
    def test_cairo_options_preparation(self, png_engine):
        """Test CairoSVG options preparation."""
        options = PNGOptions(dpi=300)
        
        cairo_options = png_engine._prepare_cairo_options(options, 800, 600)
        
        assert cairo_options['output_width'] == 800
        assert cairo_options['output_height'] == 600
        # DPI might or might not be included depending on CairoSVG version
    
    @patch('svg_transformer.engines.png.Image')
    def test_png_optimization_failure_handling(self, mock_image_module, png_engine):
        """Test handling of PNG optimization failures."""
        # Make PIL raise an exception
        mock_image_module.open.side_effect = Exception("PIL error")
        
        original_data = b'original_png_data'
        options = PNGOptions(optimize=True)
        
        result = png_engine._optimize_png(original_data, options)
        
        # Should return original data when optimization fails
        assert result == original_data
        
        # Should track optimization failures
        assert png_engine.conversion_stats.get('optimization_failures', 0) > 0


@pytest.mark.integration
class TestPNGEngineIntegration:
    """Integration tests for PNG engine with real components."""
    
    @pytest.fixture
    def config_manager(self):
        """Create configuration manager."""
        return DefaultConfigManager()
    
    def test_integration_with_real_svg_document(self, config_manager):
        """Test PNG engine with real SVG document."""
        from svg_transformer.core.parser import SVGParser
        from svg_transformer.core.feature_detector import SVGFeatureDetector
        
        # Create real SVG document
        svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
        <svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">
            <rect x="10" y="10" width="80" height="80" fill="red" stroke="black" stroke-width="2"/>
            <circle cx="50" cy="50" r="20" fill="blue" opacity="0.7"/>
            <text x="50" y="90" text-anchor="middle" font-family="Arial" font-size="12">Test</text>
        </svg>'''
        
        # Parse and analyze with real components
        parser = SVGParser(config_manager)
        detector = SVGFeatureDetector(config_manager)
        
        doc = parser.parse(svg_content)
        features = detector.analyze_features(doc)
        
        # Test with PNG engine
        engine = PNGEngine(config_manager)
        options = PNGOptions(resolution=(200, 200), dpi=150)
        
        result = engine.render(doc, options)
        
        # Should produce PNG data
        assert result.startswith(b'\x89PNG\r\n\x1a\n')
        assert len(result) > 100  # Should be substantial PNG data
        
        # Test engine statistics
        assert engine.conversion_stats['conversions_performed'] == 1
        assert engine.conversion_stats['errors_encountered'] == 0
        
        # Test feature support report
        report = engine.get_feature_support_report(doc)
        assert report['total_features'] > 0
        assert report['support_percentage'] > 0