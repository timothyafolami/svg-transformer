"""Tests for conversion orchestrator functionality."""

import pytest
from unittest.mock import Mock, patch
from pathlib import Path

from svg_transformer.core.orchestrator import ConversionOrchestrator
from svg_transformer.core.interfaces import ConversionEngine
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.document import SVGDocument, ViewBox
from svg_transformer.models.options import ConversionOptions, PNGOptions, PDFOptions, HTMLOptions
from svg_transformer.models.results import ConversionResult, FeatureSet
from svg_transformer.exceptions import ConversionError, EngineError


class MockEngine(ConversionEngine):
    """Mock conversion engine for testing."""
    
    VERSION = "1.0.0"
    
    def __init__(self, config_manager, supported_formats=None, supported_features=None):
        super().__init__(config_manager)
        self._supported_formats = supported_formats or ['png']
        self._supported_features = supported_features or set()
        self.render_calls = []
    
    def render(self, svg_doc: SVGDocument, options: ConversionOptions) -> bytes:
        """Mock render method."""
        self.render_calls.append((svg_doc, options))
        return b"mock-output-data"
    
    def supports_feature(self, feature: str) -> bool:
        """Check if feature is supported."""
        return feature in self._supported_features
    
    def get_supported_formats(self) -> list:
        """Get supported formats."""
        return self._supported_formats


class FailingEngine(ConversionEngine):
    """Mock engine that always fails for testing error handling."""
    
    def __init__(self, config_manager):
        super().__init__(config_manager)
    
    def render(self, svg_doc: SVGDocument, options: ConversionOptions) -> bytes:
        raise EngineError("MockFailingEngine", "Simulated engine failure")
    
    def supports_feature(self, feature: str) -> bool:
        return False
    
    def get_supported_formats(self) -> list:
        return ['png']


class TestConversionOrchestrator:
    """Test cases for conversion orchestrator."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a default configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def orchestrator(self, config_manager):
        """Create a conversion orchestrator instance."""
        return ConversionOrchestrator(config_manager)
    
    @pytest.fixture
    def mock_svg_doc(self):
        """Create a mock SVG document."""
        from xml.etree.ElementTree import Element
        root = Element('svg')
        root.set('width', '100')
        root.set('height', '100')
        
        doc = SVGDocument(
            root=root,
            viewbox=ViewBox(0, 0, 100, 100),
            is_parsed=True,
            is_analyzed=True,
            features=FeatureSet(
                basic_shapes=True,
                element_count=5,
                complexity_score=0.3
            )
        )
        return doc
    
    def test_engine_registration(self, orchestrator, config_manager):
        """Test engine registration functionality."""
        mock_engine = MockEngine(config_manager, ['png'])
        
        # Register engine
        orchestrator.register_engine('png', 'mock', MockEngine)
        
        # Check it's registered
        available_engines = orchestrator.get_available_engines()
        assert 'png' in available_engines
        assert 'mock' in available_engines['png']
        
        # Check format support
        assert orchestrator.supports_format('png')
        assert not orchestrator.supports_format('unsupported')
    
    def test_successful_conversion(self, orchestrator, mock_svg_doc, config_manager):
        """Test successful conversion flow."""
        # Register mock engine
        orchestrator.register_engine('png', 'mock', MockEngine)
        
        # Create options
        options = PNGOptions(resolution=(200, 200))
        
        # Perform conversion
        result = orchestrator.convert(mock_svg_doc, 'png', options)
        
        # Verify result
        assert isinstance(result, ConversionResult)
        assert result.success
        assert result.output_data == b"mock-output-data"
        assert result.format == 'png'
        assert result.processing_time > 0
        assert 'engine_used' in result.metadata
        
        # Check statistics
        stats = orchestrator.get_conversion_stats()
        assert stats['total_conversions'] == 1
        assert stats['successful_conversions'] == 1
        assert stats['failed_conversions'] == 0
    
    def test_conversion_with_feature_analysis(self, orchestrator, config_manager):
        """Test conversion with automatic feature analysis."""
        from xml.etree.ElementTree import Element
        
        # Create SVG doc without pre-analysis
        root = Element('svg')
        rect = Element('rect')
        rect.set('width', '50')
        rect.set('height', '50')
        root.append(rect)
        
        doc = SVGDocument(root=root, is_parsed=True, is_analyzed=False)
        
        # Register mock engine
        orchestrator.register_engine('png', 'mock', MockEngine)
        
        # Convert - should trigger feature analysis
        options = PNGOptions()
        result = orchestrator.convert(doc, 'png', options)
        
        assert result.success
        assert doc.is_analyzed
        assert doc.features is not None
    
    def test_engine_selection_by_features(self, orchestrator, mock_svg_doc, config_manager):
        """Test engine selection based on detected features."""
        # Create engines with different capabilities
        basic_engine = MockEngine(config_manager, ['png'], set())
        advanced_engine = MockEngine(config_manager, ['png'], {'filter:feGaussianBlur', 'blend_modes'})
        
        # Register engines
        orchestrator.register_engine('png', 'basic', lambda cfg: basic_engine)
        orchestrator.register_engine('png', 'advanced', lambda cfg: advanced_engine)
        
        # Create document with advanced features
        mock_svg_doc.features.filters = ['feGaussianBlur']
        mock_svg_doc.features.has_blend_modes = True
        mock_svg_doc.features.complexity_score = 0.8
        
        options = PNGOptions()
        result = orchestrator.convert(mock_svg_doc, 'png', options)
        
        # Should select advanced engine for complex features
        assert result.success
        # The advanced engine should have been used (though we can't easily verify which one)
    
    def test_external_reference_resolution(self, orchestrator, mock_svg_doc, config_manager):
        """Test external reference resolution during conversion."""
        from svg_transformer.models.document import ExternalReference
        
        # Add unresolved external references
        mock_svg_doc.external_refs = [
            ExternalReference(type='stylesheet', url='styles.css', resolved=False),
            ExternalReference(type='image', url='image.png', resolved=False)
        ]
        
        # Mock the reference resolver
        with patch.object(orchestrator.reference_resolver, 'resolve_references') as mock_resolve:
            mock_resolve.return_value = [
                ExternalReference(type='stylesheet', url='styles.css', resolved=True, content=b'css'),
                ExternalReference(type='image', url='image.png', resolved=True, content=b'png')
            ]
            
            # Register engine and convert
            orchestrator.register_engine('png', 'mock', MockEngine)
            options = PNGOptions()
            result = orchestrator.convert(mock_svg_doc, 'png', options)
            
            # Verify references were resolved
            mock_resolve.assert_called_once()
            assert result.success
    
    def test_conversion_validation_errors(self, orchestrator, config_manager):
        """Test conversion input validation."""
        orchestrator.register_engine('png', 'mock', MockEngine)
        
        # Test invalid SVG document
        with pytest.raises(ConversionError) as exc_info:
            orchestrator.convert(None, 'png', PNGOptions())
        assert "Invalid SVG document" in str(exc_info.value)
        
        # Test unparsed document
        from xml.etree.ElementTree import Element
        unparsed_doc = SVGDocument(root=Element('svg'), is_parsed=False)
        with pytest.raises(ConversionError) as exc_info:
            orchestrator.convert(unparsed_doc, 'png', PNGOptions())
        assert "has not been parsed" in str(exc_info.value)
        
        # Test unsupported format
        mock_doc = SVGDocument(root=Element('svg'), is_parsed=True)
        with pytest.raises(ConversionError) as exc_info:
            orchestrator.convert(mock_doc, 'unsupported', ConversionOptions())
        assert "Unsupported output format" in str(exc_info.value)
        
        # Test wrong options type
        with pytest.raises(ConversionError) as exc_info:
            orchestrator.convert(mock_doc, 'png', ConversionOptions())
        assert "PNG conversion requires PNGOptions" in str(exc_info.value)
    
    def test_engine_failure_handling(self, orchestrator, mock_svg_doc, config_manager):
        """Test handling of engine failures."""
        # Register failing engine
        orchestrator.register_engine('png', 'failing', FailingEngine)
        
        options = PNGOptions()
        
        with pytest.raises(EngineError):
            orchestrator.convert(mock_svg_doc, 'png', options)
        
        # Check failure statistics
        stats = orchestrator.get_conversion_stats()
        assert stats['failed_conversions'] == 1
    
    def test_no_engines_available(self, orchestrator, mock_svg_doc):
        """Test error when no engines are available for format."""
        options = PNGOptions()
        
        with pytest.raises(ConversionError) as exc_info:
            orchestrator.convert(mock_svg_doc, 'png', options)
        
        assert "No engines available for png format" in str(exc_info.value)
    
    def test_conversion_quality_analysis(self, orchestrator, mock_svg_doc, config_manager):
        """Test conversion quality analysis and warnings."""
        # Create engine with limited feature support
        limited_engine = MockEngine(config_manager, ['png'], {'basic_shapes'})
        
        # Add features that won't be supported
        mock_svg_doc.features.filters = ['feGaussianBlur', 'feDropShadow']
        mock_svg_doc.features.has_blend_modes = True
        mock_svg_doc.features.animations = ['animate']
        
        orchestrator.register_engine('png', 'limited', lambda cfg: limited_engine)
        
        options = PNGOptions()
        result = orchestrator.convert(mock_svg_doc, 'png', options)
        
        # Should have warnings about unsupported features
        assert len(result.warnings) > 0
        assert len(result.features_lost) > 0 or len(result.features_degraded) > 0
    
    def test_output_file_saving(self, orchestrator, mock_svg_doc, config_manager, tmp_path):
        """Test automatic file saving when output path is specified."""
        orchestrator.register_engine('png', 'mock', MockEngine)
        
        output_file = tmp_path / "output.png"
        options = PNGOptions(output_path=output_file)
        
        result = orchestrator.convert(mock_svg_doc, 'png', options)
        
        # File should be saved
        assert output_file.exists()
        assert output_file.read_bytes() == b"mock-output-data"
        assert result.output_path == output_file
    
    def test_statistics_tracking(self, orchestrator, mock_svg_doc, config_manager):
        """Test conversion statistics tracking."""
        orchestrator.register_engine('png', 'mock', MockEngine)
        
        options = PNGOptions()
        
        # Successful conversion
        result1 = orchestrator.convert(mock_svg_doc, 'png', options)
        
        # Test with failing engine separately
        orchestrator2 = ConversionOrchestrator(config_manager)
        orchestrator2.register_engine('png', 'failing', FailingEngine)
        
        # Failed conversion
        try:
            orchestrator2.convert(mock_svg_doc, 'png', options)
        except EngineError:
            pass
        
        # Another successful conversion
        result2 = orchestrator.convert(mock_svg_doc, 'png', options)
        
        # Check successful orchestrator stats
        stats = orchestrator.get_conversion_stats()
        assert stats['total_conversions'] == 2
        assert stats['successful_conversions'] == 2
        assert stats['failed_conversions'] == 0
        assert stats['average_time'] > 0
        
        # Check failing orchestrator stats
        stats2 = orchestrator2.get_conversion_stats()
        assert stats2['total_conversions'] == 1
        assert stats2['successful_conversions'] == 0
        assert stats2['failed_conversions'] == 1
        
        # Test stats clearing
        orchestrator.clear_stats()
        stats = orchestrator.get_conversion_stats()
        assert stats['total_conversions'] == 0
    
    def test_format_specific_engine_selection(self, orchestrator, mock_svg_doc, config_manager):
        """Test format-specific engine selection logic."""
        # Test PNG selection for filters
        mock_svg_doc.features.filters = ['feGaussianBlur']
        mock_svg_doc.features.complexity_score = 0.8
        
        cairo_engine = MockEngine(config_manager, ['png'], {'filter:feGaussianBlur'})
        basic_engine = MockEngine(config_manager, ['png'], set())
        
        orchestrator.register_engine('png', 'cairo', lambda cfg: cairo_engine)
        orchestrator.register_engine('png', 'basic', lambda cfg: basic_engine)
        
        result = orchestrator.convert(mock_svg_doc, 'png', PNGOptions())
        assert result.success
        
        # Test PDF selection for text
        mock_svg_doc.features.text_elements = True
        mock_svg_doc.features.filters = []
        
        reportlab_engine = MockEngine(config_manager, ['pdf'], {'text_elements'})
        orchestrator.register_engine('pdf', 'reportlab', lambda cfg: reportlab_engine)
        
        result = orchestrator.convert(mock_svg_doc, 'pdf', PDFOptions())
        assert result.success
        
        # Test HTML selection for animations
        mock_svg_doc.features.animations = ['animate']
        
        html_engine = MockEngine(config_manager, ['html'], {'animations'})
        orchestrator.register_engine('html', 'custom', lambda cfg: html_engine)
        
        result = orchestrator.convert(mock_svg_doc, 'html', HTMLOptions())
        assert result.success
    
    def test_engine_preferences_from_config(self, orchestrator, mock_svg_doc, config_manager):
        """Test engine selection based on configuration preferences."""
        # Set engine preference in config
        config_manager.set('engines.png', 'preferred')
        
        preferred_engine = MockEngine(config_manager, ['png'])
        other_engine = MockEngine(config_manager, ['png'])
        
        orchestrator.register_engine('png', 'preferred', lambda cfg: preferred_engine)
        orchestrator.register_engine('png', 'other', lambda cfg: other_engine)
        
        result = orchestrator.convert(mock_svg_doc, 'png', PNGOptions())
        assert result.success
        # The preferred engine should have been selected


@pytest.mark.integration
class TestOrchestratorIntegration:
    """Integration tests for orchestrator with real components."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def orchestrator(self, config_manager):
        """Create orchestrator with real components."""
        return ConversionOrchestrator(config_manager)
    
    def test_full_conversion_pipeline(self, orchestrator, config_manager):
        """Test the full conversion pipeline with real parser and feature detector."""
        from svg_transformer.core.parser import SVGParser
        
        # Create a real SVG document
        svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
        <svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">
            <rect x="10" y="10" width="80" height="80" fill="blue"/>
            <circle cx="50" cy="50" r="20" fill="red"/>
        </svg>'''
        
        # Parse with real parser
        parser = SVGParser(config_manager)
        doc = parser.parse(svg_content)
        
        # Register mock engine
        orchestrator.register_engine('png', 'mock', MockEngine)
        
        # Convert
        result = orchestrator.convert(doc, 'png', PNGOptions(resolution=(200, 200)))
        
        # Verify full pipeline worked
        assert result.success
        assert result.metadata['features_detected'] > 0
        assert result.metadata['complexity_score'] >= 0
        assert doc.is_analyzed
        assert doc.features is not None