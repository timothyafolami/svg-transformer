"""Tests for base conversion engine functionality."""

import pytest
from unittest.mock import Mock, patch
from xml.etree.ElementTree import Element
import time

from svg_transformer.engines.base import BaseConversionEngine
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.document import SVGDocument, ViewBox
from svg_transformer.models.options import ConversionOptions, PNGOptions
from svg_transformer.models.results import FeatureSet
from svg_transformer.exceptions import ConversionError, EngineError


class MockTestEngine(BaseConversionEngine):
    """Test implementation of base engine."""
    
    def __init__(self, config_manager, should_fail=False, processing_delay=0.0):
        super().__init__(config_manager)
        self.should_fail = should_fail
        self.processing_delay = processing_delay
        self.render_calls = []
        
        # Add some test-specific supported features
        self._supported_features.update({
            'filter:feGaussianBlur', 'gradient:linearGradient', 'animation:animate'
        })
    
    def _perform_render(self, svg_doc: SVGDocument, options: ConversionOptions) -> bytes:
        """Test render implementation."""
        self.render_calls.append((svg_doc, options))
        
        if self.processing_delay > 0:
            time.sleep(self.processing_delay)
        
        if self.should_fail:
            raise Exception("Simulated render failure")
        
        return b"test-output-data"
    
    def get_supported_formats(self) -> list:
        """Return test formats."""
        return ['test', 'mock']


class TestBaseConversionEngine:
    """Test cases for base conversion engine."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a default configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def test_engine(self, config_manager):
        """Create a test engine instance."""
        return MockTestEngine(config_manager)
    
    @pytest.fixture
    def mock_svg_doc(self):
        """Create a mock SVG document."""
        root = Element('svg')
        root.set('width', '100')
        root.set('height', '100')
        
        features = FeatureSet(
            basic_shapes=True,
            text_elements=True,
            gradients=['linearGradient'],
            filters=['feGaussianBlur'],
            element_count=10,
            complexity_score=0.4
        )
        
        doc = SVGDocument(
            root=root,
            viewbox=ViewBox(0, 0, 100, 100),
            is_parsed=True,
            is_analyzed=True,
            features=features
        )
        return doc
    
    def test_engine_initialization(self, test_engine):
        """Test engine initialization."""
        assert test_engine.VERSION == "1.0.0"
        assert test_engine.conversion_stats['conversions_performed'] == 0
        assert len(test_engine._supported_features) > 0
        assert 'basic_shapes' in test_engine._supported_features
    
    def test_successful_render(self, test_engine, mock_svg_doc):
        """Test successful rendering flow."""
        options = ConversionOptions(quality=0.8)
        
        result = test_engine.render(mock_svg_doc, options)
        
        assert result == b"test-output-data"
        assert len(test_engine.render_calls) == 1
        assert test_engine.conversion_stats['conversions_performed'] == 1
        assert test_engine.conversion_stats['errors_encountered'] == 0
        assert test_engine.conversion_stats['average_processing_time'] > 0
    
    def test_render_failure_handling(self, config_manager, mock_svg_doc):
        """Test render failure handling."""
        failing_engine = MockTestEngine(config_manager, should_fail=True)
        options = ConversionOptions()
        
        with pytest.raises(EngineError) as exc_info:
            failing_engine.render(mock_svg_doc, options)
        
        assert "Rendering failed" in str(exc_info.value)
        assert failing_engine.conversion_stats['conversions_performed'] == 1
        assert failing_engine.conversion_stats['errors_encountered'] == 1
    
    def test_input_validation(self, test_engine):
        """Test input validation."""
        options = ConversionOptions()
        
        # Test with None document
        with pytest.raises(EngineError) as exc_info:
            test_engine.render(None, options)
        assert "Invalid SVG document" in str(exc_info.value)
        
        # Test with unparsed document
        root = Element('svg')
        unparsed_doc = SVGDocument(root=root, is_parsed=False)
        with pytest.raises(EngineError) as exc_info:
            test_engine.render(unparsed_doc, options)
        assert "has not been parsed" in str(exc_info.value)
    
    def test_options_validation(self, test_engine):
        """Test options validation."""
        root = Element('svg')
        doc = SVGDocument(root=root, is_parsed=True)
        
        # Test invalid quality (should raise ValueError during ConversionOptions creation)
        with pytest.raises(ValueError):
            ConversionOptions(quality=1.5)
        
        with pytest.raises(ValueError):
            ConversionOptions(quality=-0.1)
        
        # Test valid options
        result = test_engine.render(doc, ConversionOptions(quality=0.5))
        assert result == b"test-output-data"
    
    def test_feature_support_checking(self, test_engine):
        """Test feature support checking."""
        # Test exact matches
        assert test_engine.supports_feature('basic_shapes')
        assert test_engine.supports_feature('filter:feGaussianBlur')
        assert test_engine.supports_feature('gradient:linearGradient')
        
        # Test category matches
        assert test_engine.supports_feature('gradients')  # Should match gradient:*
        assert test_engine.supports_feature('filters')    # Should match filter:*
        
        # Test unsupported features
        assert not test_engine.supports_feature('unsupported_feature')
        assert not test_engine.supports_feature('filter:unsupported')
    
    def test_strict_mode_validation(self, config_manager, mock_svg_doc):
        """Test strict mode feature validation."""
        # Enable strict mode
        config_manager.set('validation.strict_mode', True)
        engine = MockTestEngine(config_manager)
        
        # Add unsupported feature to document
        mock_svg_doc.features.filters.append('feUnsupported')
        
        options = ConversionOptions()
        
        with pytest.raises(EngineError) as exc_info:
            engine.render(mock_svg_doc, options)
        
        assert "Unsupported features in strict mode" in str(exc_info.value)
    
    def test_engine_info(self, test_engine):
        """Test engine information retrieval."""
        info = test_engine.get_engine_info()
        
        assert info['name'] == 'MockTestEngine'
        assert info['version'] == '1.0.0'
        assert 'test' in info['supported_formats']
        assert 'mock' in info['supported_formats']
        assert 'basic_shapes' in info['supported_features']
        assert 'statistics' in info
        assert 'configuration' in info
    
    def test_performance_metrics(self, test_engine, mock_svg_doc):
        """Test performance metrics tracking."""
        options = ConversionOptions()
        
        # Initial metrics
        metrics = test_engine.get_performance_metrics()
        assert metrics['conversions_performed'] == 0
        assert metrics['success_rate'] == 0.0
        
        # After successful conversion
        test_engine.render(mock_svg_doc, options)
        metrics = test_engine.get_performance_metrics()
        assert metrics['conversions_performed'] == 1
        assert metrics['success_rate'] == 1.0
        assert metrics['average_processing_time'] > 0
        
        # After failed conversion
        failing_engine = MockTestEngine(test_engine.config, should_fail=True)
        try:
            failing_engine.render(mock_svg_doc, options)
        except EngineError:
            pass
        
        metrics = failing_engine.get_performance_metrics()
        assert metrics['conversions_performed'] == 1
        assert metrics['success_rate'] == 0.0
        assert metrics['errors_encountered'] == 1
    
    def test_statistics_reset(self, test_engine, mock_svg_doc):
        """Test statistics reset functionality."""
        options = ConversionOptions()
        
        # Perform some conversions
        test_engine.render(mock_svg_doc, options)
        test_engine.render(mock_svg_doc, options)
        
        assert test_engine.conversion_stats['conversions_performed'] == 2
        
        # Reset stats
        test_engine.reset_stats()
        assert test_engine.conversion_stats['conversions_performed'] == 0
        assert test_engine.conversion_stats['total_processing_time'] == 0.0
    
    def test_feature_management(self, test_engine):
        """Test dynamic feature management."""
        # Add new feature
        test_engine.add_supported_feature('new_feature')
        assert test_engine.supports_feature('new_feature')
        
        # Remove feature
        test_engine.remove_supported_feature('new_feature')
        assert not test_engine.supports_feature('new_feature')
        
        # Remove non-existent feature (should not error)
        test_engine.remove_supported_feature('non_existent')
    
    def test_feature_support_report(self, test_engine, mock_svg_doc):
        """Test feature support report generation."""
        report = test_engine.get_feature_support_report(mock_svg_doc)
        
        assert 'total_features' in report
        assert 'supported_features' in report
        assert 'unsupported_features' in report
        assert 'support_percentage' in report
        assert 'warnings' in report
        assert 'complexity_score' in report
        
        assert report['total_features'] > 0
        assert 0 <= report['support_percentage'] <= 100
        assert report['complexity_score'] == 0.4
    
    def test_feature_support_report_no_features(self, test_engine):
        """Test feature support report with no features."""
        root = Element('svg')
        doc = SVGDocument(root=root, is_parsed=True, features=None)
        
        report = test_engine.get_feature_support_report(doc)
        
        assert report['total_features'] == 0
        assert report['support_percentage'] == 100.0
        assert 'No feature analysis available' in report['warnings']
    
    def test_preprocessing_and_postprocessing(self, test_engine, mock_svg_doc):
        """Test preprocessing and postprocessing hooks."""
        options = ConversionOptions()
        
        # Mock the preprocessing and postprocessing methods
        original_preprocess = test_engine._preprocess_document
        original_postprocess = test_engine._postprocess_output
        
        preprocess_called = False
        postprocess_called = False
        
        def mock_preprocess(doc, opts):
            nonlocal preprocess_called
            preprocess_called = True
            return original_preprocess(doc, opts)
        
        def mock_postprocess(data, doc, opts):
            nonlocal postprocess_called
            postprocess_called = True
            return original_postprocess(data, doc, opts)
        
        test_engine._preprocess_document = mock_preprocess
        test_engine._postprocess_output = mock_postprocess
        
        result = test_engine.render(mock_svg_doc, options)
        
        assert preprocess_called
        assert postprocess_called
        assert result == b"test-output-data"
    
    def test_unsupported_features_detection(self, test_engine, mock_svg_doc):
        """Test detection of unsupported features."""
        # Add some unsupported features
        mock_svg_doc.features.filters.append('feUnsupportedFilter')
        mock_svg_doc.features.animations.append('unsupportedAnimation')
        mock_svg_doc.features.masks = True
        
        unsupported = test_engine._check_unsupported_features(mock_svg_doc.features)
        
        assert 'filter:feUnsupportedFilter' in unsupported
        assert 'animation:unsupportedAnimation' in unsupported
        assert 'masks' in unsupported
    
    def test_processing_time_tracking(self, config_manager, mock_svg_doc):
        """Test processing time tracking."""
        # Create engine with processing delay
        engine = MockTestEngine(config_manager, processing_delay=0.1)
        options = ConversionOptions()
        
        start_time = time.time()
        engine.render(mock_svg_doc, options)
        actual_time = time.time() - start_time
        
        # Check that processing time was tracked
        metrics = engine.get_performance_metrics()
        assert metrics['average_processing_time'] > 0.05  # Should be at least 50ms
        assert metrics['average_processing_time'] <= actual_time + 0.01  # Allow small margin
    
    def test_configuration_integration(self, config_manager):
        """Test configuration integration."""
        # Set custom configuration
        config_manager.set('performance.max_processing_time', 600)
        config_manager.set('performance.memory_limit_mb', 2048)
        config_manager.set('fallback.enabled', False)
        
        engine = MockTestEngine(config_manager)
        
        assert engine.max_processing_time == 600
        assert engine.memory_limit_mb == 2048
        assert engine.enable_fallbacks == False
        
        info = engine.get_engine_info()
        assert info['configuration']['max_processing_time'] == 600
        assert info['configuration']['memory_limit_mb'] == 2048
        assert info['configuration']['enable_fallbacks'] == False


@pytest.mark.integration
class TestBaseEngineIntegration:
    """Integration tests for base engine with real components."""
    
    @pytest.fixture
    def config_manager(self):
        """Create configuration manager."""
        return DefaultConfigManager()
    
    def test_integration_with_real_svg_document(self, config_manager):
        """Test base engine with real SVG document from parser."""
        from svg_transformer.core.parser import SVGParser
        from svg_transformer.core.feature_detector import SVGFeatureDetector
        
        # Create real SVG document
        svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
        <svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
            <defs>
                <linearGradient id="grad1">
                    <stop offset="0%" stop-color="red"/>
                    <stop offset="100%" stop-color="blue"/>
                </linearGradient>
                <filter id="blur">
                    <feGaussianBlur stdDeviation="3"/>
                </filter>
            </defs>
            <rect x="10" y="10" width="180" height="180" fill="url(#grad1)" filter="url(#blur)"/>
            <text x="100" y="100" text-anchor="middle">Test</text>
        </svg>'''
        
        # Parse and analyze with real components
        parser = SVGParser(config_manager)
        detector = SVGFeatureDetector(config_manager)
        
        doc = parser.parse(svg_content)
        features = detector.analyze_features(doc)
        
        # Test with base engine (disable strict mode for integration test)
        config_manager.set('validation.strict_mode', False)
        engine = MockTestEngine(config_manager)
        options = ConversionOptions(quality=0.8)
        
        result = engine.render(doc, options)
        
        assert result == b"test-output-data"
        assert engine.conversion_stats['conversions_performed'] == 1
        
        # Test feature support report
        report = engine.get_feature_support_report(doc)
        assert report['total_features'] > 0
        assert report['complexity_score'] > 0