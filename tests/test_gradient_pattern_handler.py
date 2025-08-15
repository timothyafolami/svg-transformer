"""Tests for gradient and pattern handler."""

import pytest
from xml.etree.ElementTree import Element, SubElement
from unittest.mock import Mock

from svg_transformer.handlers.gradient_pattern_handler import GradientPatternHandler, GradientStop
from svg_transformer.models.results import GradientResult, PatternResult


class TestGradientPatternHandler:
    """Test cases for GradientPatternHandler."""
    
    @pytest.fixture
    def handler(self):
        """Create a GradientPatternHandler instance."""
        return GradientPatternHandler()
    
    @pytest.fixture
    def sample_context(self):
        """Create a sample processing context."""
        return {
            'dpi': 300,
            'scale_factor': 1.0,
            'png_options': Mock()
        }
    
    def test_can_handle_linear_gradient(self, handler):
        """Test handler can identify linear gradients."""
        linear_elem = Element('linearGradient')
        assert handler.can_handle(linear_elem)
    
    def test_can_handle_radial_gradient(self, handler):
        """Test handler can identify radial gradients."""
        radial_elem = Element('radialGradient')
        assert handler.can_handle(radial_elem)
    
    def test_can_handle_pattern(self, handler):
        """Test handler can identify patterns."""
        pattern_elem = Element('pattern')
        assert handler.can_handle(pattern_elem)
    
    def test_cannot_handle_unsupported_element(self, handler):
        """Test handler rejects unsupported elements."""
        rect_elem = Element('rect')
        assert not handler.can_handle(rect_elem)
    
    def test_process_linear_gradient_basic(self, handler, sample_context):
        """Test processing of basic linear gradient."""
        linear_elem = Element('linearGradient')
        linear_elem.set('id', 'grad1')
        linear_elem.set('x1', '0%')
        linear_elem.set('y1', '0%')
        linear_elem.set('x2', '100%')
        linear_elem.set('y2', '0%')
        
        # Add gradient stops
        stop1 = SubElement(linear_elem, 'stop')
        stop1.set('offset', '0%')
        stop1.set('stop-color', '#ff0000')
        
        stop2 = SubElement(linear_elem, 'stop')
        stop2.set('offset', '100%')
        stop2.set('stop-color', '#0000ff')
        
        result = handler.process(linear_elem, sample_context)
        
        assert isinstance(result, GradientResult)
        assert result.success
        assert result.gradient_type == 'linear'
        assert result.stops_count == 2
        assert result.processed_data['id'] == 'grad1'
        assert result.processed_data['type'] == 'linear'
        assert 'css_equivalent' in result.processed_data
    
    def test_process_linear_gradient_with_angle(self, handler, sample_context):
        """Test processing of linear gradient with angle."""
        linear_elem = Element('linearGradient')
        linear_elem.set('id', 'grad2')
        linear_elem.set('x1', '0%')
        linear_elem.set('y1', '0%')
        linear_elem.set('x2', '0%')
        linear_elem.set('y2', '100%')  # Vertical gradient
        
        # Add gradient stops
        stop1 = SubElement(linear_elem, 'stop')
        stop1.set('offset', '0%')
        stop1.set('stop-color', 'red')
        
        stop2 = SubElement(linear_elem, 'stop')
        stop2.set('offset', '100%')
        stop2.set('stop-color', 'blue')
        
        result = handler.process(linear_elem, sample_context)
        
        assert result.success
        assert result.gradient_type == 'linear'
        assert result.processed_data['coordinates']['x1'] == 0.0
        assert result.processed_data['coordinates']['y1'] == 0.0
        assert result.processed_data['coordinates']['x2'] == 0.0
        assert result.processed_data['coordinates']['y2'] == 1.0
    
    def test_process_radial_gradient_basic(self, handler, sample_context):
        """Test processing of basic radial gradient."""
        radial_elem = Element('radialGradient')
        radial_elem.set('id', 'radial1')
        radial_elem.set('cx', '50%')
        radial_elem.set('cy', '50%')
        radial_elem.set('r', '50%')
        
        # Add gradient stops
        stop1 = SubElement(radial_elem, 'stop')
        stop1.set('offset', '0%')
        stop1.set('stop-color', '#ffffff')
        
        stop2 = SubElement(radial_elem, 'stop')
        stop2.set('offset', '100%')
        stop2.set('stop-color', '#000000')
        
        result = handler.process(radial_elem, sample_context)
        
        assert isinstance(result, GradientResult)
        assert result.success
        assert result.gradient_type == 'radial'
        assert result.stops_count == 2
        assert result.processed_data['id'] == 'radial1'
        assert result.processed_data['type'] == 'radial'
        assert result.processed_data['coordinates']['cx'] == 0.5
        assert result.processed_data['coordinates']['cy'] == 0.5
        assert result.processed_data['coordinates']['r'] == 0.5
    
    def test_process_radial_gradient_with_focal_point(self, handler, sample_context):
        """Test processing of radial gradient with focal point."""
        radial_elem = Element('radialGradient')
        radial_elem.set('id', 'radial2')
        radial_elem.set('cx', '50%')
        radial_elem.set('cy', '50%')
        radial_elem.set('r', '50%')
        radial_elem.set('fx', '25%')
        radial_elem.set('fy', '25%')
        
        # Add gradient stops
        stop1 = SubElement(radial_elem, 'stop')
        stop1.set('offset', '0%')
        stop1.set('stop-color', 'yellow')
        
        stop2 = SubElement(radial_elem, 'stop')
        stop2.set('offset', '100%')
        stop2.set('stop-color', 'orange')
        
        result = handler.process(radial_elem, sample_context)
        
        assert result.success
        assert result.gradient_type == 'radial'
        assert result.processed_data['coordinates']['fx'] == 0.25
        assert result.processed_data['coordinates']['fy'] == 0.25
    
    def test_process_pattern_basic(self, handler, sample_context):
        """Test processing of basic pattern."""
        pattern_elem = Element('pattern')
        pattern_elem.set('id', 'pattern1')
        pattern_elem.set('x', '0')
        pattern_elem.set('y', '0')
        pattern_elem.set('width', '10')
        pattern_elem.set('height', '10')
        pattern_elem.set('patternUnits', 'userSpaceOnUse')
        
        # Add pattern content
        rect = SubElement(pattern_elem, 'rect')
        rect.set('x', '0')
        rect.set('y', '0')
        rect.set('width', '5')
        rect.set('height', '5')
        rect.set('fill', 'red')
        
        result = handler.process(pattern_elem, sample_context)
        
        assert isinstance(result, PatternResult)
        assert result.success
        assert result.pattern_type == 'pattern'
        assert result.processed_data['id'] == 'pattern1'
        assert result.processed_data['dimensions']['width'] == 10.0
        assert result.processed_data['dimensions']['height'] == 10.0
        assert len(result.processed_data['content']) == 1
        assert result.processed_data['content'][0]['tag'] == 'rect'
    
    def test_process_pattern_with_transform(self, handler, sample_context):
        """Test processing of pattern with transform."""
        pattern_elem = Element('pattern')
        pattern_elem.set('id', 'pattern2')
        pattern_elem.set('x', '0')
        pattern_elem.set('y', '0')
        pattern_elem.set('width', '20')
        pattern_elem.set('height', '20')
        pattern_elem.set('patternTransform', 'rotate(45)')
        
        # Add pattern content
        circle = SubElement(pattern_elem, 'circle')
        circle.set('cx', '10')
        circle.set('cy', '10')
        circle.set('r', '5')
        circle.set('fill', 'blue')
        
        result = handler.process(pattern_elem, sample_context)
        
        assert result.success
        assert result.has_transforms
        assert result.processed_data['transform'] == 'rotate(45)'
        assert result.processed_data['has_transforms']
    
    def test_gradient_stops_parsing(self, handler, sample_context):
        """Test parsing of gradient stops with various formats."""
        linear_elem = Element('linearGradient')
        linear_elem.set('id', 'grad_stops')
        
        # Stop with hex color
        stop1 = SubElement(linear_elem, 'stop')
        stop1.set('offset', '0%')
        stop1.set('stop-color', '#ff6b6b')
        stop1.set('stop-opacity', '0.8')
        
        # Stop with named color
        stop2 = SubElement(linear_elem, 'stop')
        stop2.set('offset', '50%')
        stop2.set('stop-color', 'green')
        
        # Stop with rgb color and style
        stop3 = SubElement(linear_elem, 'stop')
        stop3.set('offset', '100%')
        stop3.set('style', 'stop-color:rgb(100,150,200);stop-opacity:0.9')
        
        result = handler.process(linear_elem, sample_context)
        
        assert result.success
        assert result.stops_count == 3
        
        stops = result.processed_data['stops']
        assert stops[0].offset == 0.0
        assert stops[0].color == '#ff6b6b'
        assert stops[0].opacity == 0.8
        
        assert stops[1].offset == 0.5
        assert stops[1].color == 'green'
        assert stops[1].opacity == 1.0
        
        assert stops[2].offset == 1.0
        assert stops[2].opacity == 0.9
    
    def test_gradient_without_stops(self, handler, sample_context):
        """Test gradient processing with no stops (should add defaults)."""
        linear_elem = Element('linearGradient')
        linear_elem.set('id', 'grad_no_stops')
        
        result = handler.process(linear_elem, sample_context)
        
        assert result.success
        assert result.stops_count == 2  # Default stops added
        
        stops = result.processed_data['stops']
        assert stops[0].offset == 0.0
        assert stops[0].color == 'black'
        assert stops[1].offset == 1.0
        assert stops[1].color == 'white'
    
    def test_gradient_with_single_stop(self, handler, sample_context):
        """Test gradient processing with single stop (should duplicate)."""
        linear_elem = Element('linearGradient')
        linear_elem.set('id', 'grad_single_stop')
        
        stop = SubElement(linear_elem, 'stop')
        stop.set('offset', '0%')
        stop.set('stop-color', 'red')
        
        result = handler.process(linear_elem, sample_context)
        
        assert result.success
        assert result.stops_count == 2  # Stop duplicated
        
        stops = result.processed_data['stops']
        assert stops[0].offset == 0.0
        assert stops[0].color == 'red'
        assert stops[1].offset == 1.0
        assert stops[1].color == 'red'
    
    def test_css_linear_gradient_generation(self, handler, sample_context):
        """Test CSS linear gradient generation."""
        linear_elem = Element('linearGradient')
        linear_elem.set('x1', '0%')
        linear_elem.set('y1', '0%')
        linear_elem.set('x2', '100%')
        linear_elem.set('y2', '0%')  # Horizontal gradient
        
        stop1 = SubElement(linear_elem, 'stop')
        stop1.set('offset', '0%')
        stop1.set('stop-color', '#ff0000')
        
        stop2 = SubElement(linear_elem, 'stop')
        stop2.set('offset', '100%')
        stop2.set('stop-color', '#0000ff')
        
        result = handler.process(linear_elem, sample_context)
        
        assert result.success
        css_gradient = result.processed_data['css_equivalent']
        assert 'linear-gradient(' in css_gradient
        assert '#ff0000 0%' in css_gradient
        assert '#0000ff 100%' in css_gradient
    
    def test_css_radial_gradient_generation(self, handler, sample_context):
        """Test CSS radial gradient generation."""
        radial_elem = Element('radialGradient')
        radial_elem.set('cx', '50%')
        radial_elem.set('cy', '50%')
        radial_elem.set('r', '50%')
        
        stop1 = SubElement(radial_elem, 'stop')
        stop1.set('offset', '0%')
        stop1.set('stop-color', 'white')
        
        stop2 = SubElement(radial_elem, 'stop')
        stop2.set('offset', '100%')
        stop2.set('stop-color', 'black')
        
        result = handler.process(radial_elem, sample_context)
        
        assert result.success
        css_gradient = result.processed_data['css_equivalent']
        assert 'radial-gradient(' in css_gradient
        assert 'circle at 50% 50%' in css_gradient
        assert 'white 0%' in css_gradient
        assert 'black 100%' in css_gradient
    
    def test_coordinate_parsing(self, handler):
        """Test coordinate parsing with various units."""
        assert handler._parse_coordinate('50%') == 0.5
        assert handler._parse_coordinate('100px') == 100.0
        assert handler._parse_coordinate('0') == 0.0
        assert handler._parse_coordinate('1.5em') == 1.5
        assert handler._parse_coordinate('') == 0.0
        assert handler._parse_coordinate('invalid') == 0.0
    
    def test_style_string_parsing(self, handler):
        """Test CSS style string parsing."""
        style = 'stop-color:#ff0000;stop-opacity:0.5;other-prop:value'
        props = handler._parse_style_string(style)
        
        assert props['stop-color'] == '#ff0000'
        assert props['stop-opacity'] == '0.5'
        assert props['other-prop'] == 'value'
    
    def test_gradient_caching(self, handler, sample_context):
        """Test gradient result caching."""
        linear_elem = Element('linearGradient')
        linear_elem.set('id', 'cached_grad')
        
        stop = SubElement(linear_elem, 'stop')
        stop.set('offset', '0%')
        stop.set('stop-color', 'red')
        
        # Process twice
        result1 = handler.process(linear_elem, sample_context)
        result2 = handler.process(linear_elem, sample_context)
        
        assert result1.success
        assert result2.success
        
        # Should be cached
        cached_result = handler.get_processed_gradient('cached_grad')
        assert cached_result is not None
        assert cached_result.gradient_type == 'linear'
    
    def test_pattern_caching(self, handler, sample_context):
        """Test pattern result caching."""
        pattern_elem = Element('pattern')
        pattern_elem.set('id', 'cached_pattern')
        pattern_elem.set('width', '10')
        pattern_elem.set('height', '10')
        
        # Process twice
        result1 = handler.process(pattern_elem, sample_context)
        result2 = handler.process(pattern_elem, sample_context)
        
        assert result1.success
        assert result2.success
        
        # Should be cached
        cached_result = handler.get_processed_pattern('cached_pattern')
        assert cached_result is not None
        assert cached_result.pattern_type == 'pattern'
    
    def test_clear_cache(self, handler, sample_context):
        """Test cache clearing functionality."""
        linear_elem = Element('linearGradient')
        linear_elem.set('id', 'test_clear')
        
        stop = SubElement(linear_elem, 'stop')
        stop.set('offset', '0%')
        stop.set('stop-color', 'blue')
        
        # Process and cache
        handler.process(linear_elem, sample_context)
        assert handler.get_processed_gradient('test_clear') is not None
        
        # Clear cache
        handler.clear_cache()
        assert handler.get_processed_gradient('test_clear') is None
    
    def test_get_supported_types(self, handler):
        """Test getting supported gradient and pattern types."""
        gradients = handler.get_supported_gradients()
        patterns = handler.get_supported_patterns()
        
        assert 'linearGradient' in gradients
        assert 'radialGradient' in gradients
        assert 'pattern' in patterns
    
    def test_error_handling(self, handler, sample_context):
        """Test error handling for invalid elements."""
        # Test unsupported element
        unsupported_elem = Element('unsupportedGradient')
        result = handler.process(unsupported_elem, sample_context)
        
        assert not result.success
        assert 'Unsupported gradient/pattern type' in result.error_message


class TestGradientStop:
    """Test cases for GradientStop class."""
    
    def test_gradient_stop_creation(self):
        """Test creating gradient stops."""
        stop = GradientStop(0.5, '#ff0000', 0.8)
        
        assert stop.offset == 0.5
        assert stop.color == '#ff0000'
        assert stop.opacity == 0.8
    
    def test_color_parsing_hex(self):
        """Test hex color parsing."""
        stop = GradientStop(0.0, '#ff0000')
        r, g, b = stop._parse_color_to_rgb('#ff0000')
        
        assert r == 1.0
        assert g == 0.0
        assert b == 0.0
    
    def test_color_parsing_hex_short(self):
        """Test short hex color parsing."""
        stop = GradientStop(0.0, '#f00')
        r, g, b = stop._parse_color_to_rgb('#f00')
        
        assert r == 1.0
        assert g == 0.0
        assert b == 0.0
    
    def test_color_parsing_rgb(self):
        """Test RGB color parsing."""
        stop = GradientStop(0.0, 'rgb(255, 128, 0)')
        r, g, b = stop._parse_color_to_rgb('rgb(255, 128, 0)')
        
        assert r == 1.0
        assert abs(g - 128/255.0) < 0.01
        assert b == 0.0
    
    def test_color_parsing_named(self):
        """Test named color parsing."""
        stop = GradientStop(0.0, 'red')
        r, g, b = stop._parse_color_to_rgb('red')
        
        assert r == 1.0
        assert g == 0.0
        assert b == 0.0
    
    def test_color_parsing_invalid(self):
        """Test invalid color parsing (should default to black)."""
        stop = GradientStop(0.0, 'invalid-color')
        r, g, b = stop._parse_color_to_rgb('invalid-color')
        
        assert r == 0.0
        assert g == 0.0
        assert b == 0.0
    
    def test_to_rgba(self):
        """Test RGBA conversion."""
        stop = GradientStop(0.0, '#ff0000', 0.5)
        r, g, b, a = stop.to_rgba()
        
        assert r == 1.0
        assert g == 0.0
        assert b == 0.0
        assert a == 0.5