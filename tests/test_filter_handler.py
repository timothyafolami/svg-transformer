"""Tests for filter effects handler."""

import pytest
from xml.etree.ElementTree import Element, fromstring
from unittest.mock import Mock, patch

from svg_transformer.handlers.filter_handler import FilterHandler, FilterEffect
from svg_transformer.models.results import FilterResult
from svg_transformer.exceptions import FilterError


class TestFilterHandler:
    """Test cases for filter effects handler."""
    
    @pytest.fixture
    def filter_handler(self):
        """Create a filter handler instance."""
        return FilterHandler()
    
    @pytest.fixture
    def sample_context(self):
        """Create sample processing context."""
        return {
            'png_options': Mock(),
            'dpi': 300,
            'scale_factor': 1.0
        }
    
    def test_handler_initialization(self, filter_handler):
        """Test filter handler initialization."""
        assert len(filter_handler.SUPPORTED_FILTERS) > 0
        assert 'feGaussianBlur' in filter_handler.SUPPORTED_FILTERS
        assert 'feDropShadow' in filter_handler.SUPPORTED_FILTERS
        assert len(filter_handler.FALLBACK_FILTERS) > 0
        assert filter_handler.processed_filters == {}
        assert filter_handler.filter_cache == {}
    
    def test_can_handle_filter_container(self, filter_handler):
        """Test detection of filter container elements."""
        filter_elem = Element('filter')
        filter_elem.set('id', 'test-filter')
        
        assert filter_handler.can_handle(filter_elem)
    
    def test_can_handle_filter_primitives(self, filter_handler):
        """Test detection of filter primitive elements."""
        blur_elem = Element('feGaussianBlur')
        assert filter_handler.can_handle(blur_elem)
        
        shadow_elem = Element('feDropShadow')
        assert filter_handler.can_handle(shadow_elem)
        
        offset_elem = Element('feOffset')
        assert filter_handler.can_handle(offset_elem)
        
        unsupported_elem = Element('feUnsupported')
        assert not filter_handler.can_handle(unsupported_elem)
    
    def test_can_handle_namespaced_elements(self, filter_handler):
        """Test detection of namespaced filter elements."""
        namespaced_elem = Element('{http://www.w3.org/2000/svg}feGaussianBlur')
        assert filter_handler.can_handle(namespaced_elem)
    
    def test_process_gaussian_blur_basic(self, filter_handler, sample_context):
        """Test processing of basic Gaussian blur filter."""
        blur_elem = Element('feGaussianBlur')
        blur_elem.set('stdDeviation', '3')
        blur_elem.set('in', 'SourceGraphic')
        blur_elem.set('result', 'blur-result')
        
        result = filter_handler.process(blur_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feGaussianBlur'
        assert result.processed_data['std_x'] == 3.0
        assert result.processed_data['std_y'] == 3.0
        assert result.processed_data['input'] == 'SourceGraphic'
        assert result.processed_data['result'] == 'blur-result'
        assert 'css_equivalent' in result.processed_data
        assert 'blur(3px)' in result.processed_data['css_equivalent']
    
    def test_process_gaussian_blur_two_values(self, filter_handler, sample_context):
        """Test processing of Gaussian blur with separate X and Y values."""
        blur_elem = Element('feGaussianBlur')
        blur_elem.set('stdDeviation', '2 4')
        
        result = filter_handler.process(blur_elem, sample_context)
        
        assert result.success
        assert result.processed_data['std_x'] == 2.0
        assert result.processed_data['std_y'] == 4.0
        assert 'blur(4px)' in result.processed_data['css_equivalent']  # Uses max value
    
    def test_process_gaussian_blur_invalid_params(self, filter_handler, sample_context):
        """Test processing of Gaussian blur with invalid parameters."""
        blur_elem = Element('feGaussianBlur')
        blur_elem.set('stdDeviation', 'invalid')
        
        result = filter_handler.process(blur_elem, sample_context)
        
        assert not result.success
        assert result.filter_type == 'feGaussianBlur'
        assert 'Invalid blur parameters' in result.error_message
    
    def test_process_drop_shadow(self, filter_handler, sample_context):
        """Test processing of drop shadow filter."""
        shadow_elem = Element('feDropShadow')
        shadow_elem.set('dx', '2')
        shadow_elem.set('dy', '3')
        shadow_elem.set('stdDeviation', '1.5')
        shadow_elem.set('flood-color', 'red')
        shadow_elem.set('flood-opacity', '0.8')
        
        result = filter_handler.process(shadow_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feDropShadow'
        assert result.processed_data['dx'] == 2.0
        assert result.processed_data['dy'] == 3.0
        assert result.processed_data['blur'] == 1.5
        assert result.processed_data['color'] == 'red'
        assert result.processed_data['opacity'] == 0.8
        assert 'drop-shadow(2.0px 3.0px 1.5px red)' in result.processed_data['css_equivalent']
    
    def test_process_offset(self, filter_handler, sample_context):
        """Test processing of offset filter."""
        offset_elem = Element('feOffset')
        offset_elem.set('dx', '5')
        offset_elem.set('dy', '-2')
        offset_elem.set('in', 'SourceAlpha')
        
        result = filter_handler.process(offset_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feOffset'
        assert result.processed_data['dx'] == 5.0
        assert result.processed_data['dy'] == -2.0
        assert result.processed_data['input'] == 'SourceAlpha'
        assert 'translate(5.0, -2.0)' in result.processed_data['transform_equivalent']
    
    def test_process_flood(self, filter_handler, sample_context):
        """Test processing of flood filter."""
        flood_elem = Element('feFlood')
        flood_elem.set('flood-color', '#ff0000')
        flood_elem.set('flood-opacity', '0.5')
        flood_elem.set('result', 'flood-result')
        
        result = filter_handler.process(flood_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feFlood'
        assert result.processed_data['color'] == '#ff0000'
        assert result.processed_data['opacity'] == 0.5
        assert result.processed_data['result'] == 'flood-result'
        assert 'rgba_equivalent' in result.processed_data
    
    def test_process_color_matrix_saturate(self, filter_handler, sample_context):
        """Test processing of color matrix filter with saturate type."""
        matrix_elem = Element('feColorMatrix')
        matrix_elem.set('type', 'saturate')
        matrix_elem.set('values', '0.5')
        
        result = filter_handler.process(matrix_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feColorMatrix'
        assert result.processed_data['type'] == 'saturate'
        assert result.processed_data['value'] == 0.5
        assert 'saturate(0.5)' in result.processed_data['css_equivalent']
    
    def test_process_color_matrix_hue_rotate(self, filter_handler, sample_context):
        """Test processing of color matrix filter with hue rotate."""
        matrix_elem = Element('feColorMatrix')
        matrix_elem.set('type', 'hueRotate')
        matrix_elem.set('values', '90')
        
        result = filter_handler.process(matrix_elem, sample_context)
        
        assert result.success
        assert result.processed_data['type'] == 'hueRotate'
        assert result.processed_data['value'] == 90.0
        assert 'hue-rotate(90deg)' in result.processed_data['css_equivalent']
    
    def test_process_color_matrix_full_matrix(self, filter_handler, sample_context):
        """Test processing of color matrix filter with full matrix."""
        matrix_elem = Element('feColorMatrix')
        matrix_elem.set('type', 'matrix')
        # 4x5 matrix (20 values)
        matrix_values = ' '.join([str(i/10) for i in range(20)])
        matrix_elem.set('values', matrix_values)
        
        result = filter_handler.process(matrix_elem, sample_context)
        
        assert result.success
        assert result.processed_data['type'] == 'matrix'
        assert len(result.processed_data['values']) == 20
        assert result.processed_data['values'][0] == 0.0
        assert result.processed_data['values'][19] == 1.9
    
    def test_process_color_matrix_invalid_matrix(self, filter_handler, sample_context):
        """Test processing of color matrix with invalid matrix size."""
        matrix_elem = Element('feColorMatrix')
        matrix_elem.set('type', 'matrix')
        matrix_elem.set('values', '1 2 3')  # Too few values
        
        result = filter_handler.process(matrix_elem, sample_context)
        
        assert not result.success
        assert 'requires 20 values' in result.error_message
    
    def test_process_morphology(self, filter_handler, sample_context):
        """Test processing of morphology filter."""
        morph_elem = Element('feMorphology')
        morph_elem.set('operator', 'dilate')
        morph_elem.set('radius', '2 3')
        
        result = filter_handler.process(morph_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feMorphology'
        assert result.processed_data['operator'] == 'dilate'
        assert result.processed_data['radius_x'] == 2.0
        assert result.processed_data['radius_y'] == 3.0
    
    def test_process_composite(self, filter_handler, sample_context):
        """Test processing of composite filter."""
        comp_elem = Element('feComposite')
        comp_elem.set('operator', 'over')
        comp_elem.set('in', 'SourceGraphic')
        comp_elem.set('in2', 'BackgroundImage')
        
        result = filter_handler.process(comp_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feComposite'
        assert result.processed_data['operator'] == 'over'
        assert result.processed_data['input'] == 'SourceGraphic'
        assert result.processed_data['input2'] == 'BackgroundImage'
    
    def test_process_composite_arithmetic(self, filter_handler, sample_context):
        """Test processing of composite filter with arithmetic operator."""
        comp_elem = Element('feComposite')
        comp_elem.set('operator', 'arithmetic')
        comp_elem.set('k1', '0.1')
        comp_elem.set('k2', '0.2')
        comp_elem.set('k3', '0.3')
        comp_elem.set('k4', '0.4')
        
        result = filter_handler.process(comp_elem, sample_context)
        
        assert result.success
        assert result.processed_data['operator'] == 'arithmetic'
        assert result.processed_data['k1'] == 0.1
        assert result.processed_data['k2'] == 0.2
        assert result.processed_data['k3'] == 0.3
        assert result.processed_data['k4'] == 0.4
    
    def test_process_blend(self, filter_handler, sample_context):
        """Test processing of blend filter."""
        blend_elem = Element('feBlend')
        blend_elem.set('mode', 'multiply')
        blend_elem.set('in', 'SourceGraphic')
        blend_elem.set('in2', 'BackgroundImage')
        
        result = filter_handler.process(blend_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feBlend'
        assert result.processed_data['mode'] == 'multiply'
        assert 'mix-blend-mode: multiply' in result.processed_data['css_equivalent']
    
    def test_process_turbulence(self, filter_handler, sample_context):
        """Test processing of turbulence filter."""
        turb_elem = Element('feTurbulence')
        turb_elem.set('baseFrequency', '0.1 0.2')
        turb_elem.set('numOctaves', '3')
        turb_elem.set('seed', '42')
        turb_elem.set('type', 'fractalNoise')
        
        result = filter_handler.process(turb_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feTurbulence'
        assert result.processed_data['base_frequency_x'] == 0.1
        assert result.processed_data['base_frequency_y'] == 0.2
        assert result.processed_data['num_octaves'] == 3
        assert result.processed_data['seed'] == 42
        assert result.processed_data['type'] == 'fractalNoise'
    
    def test_process_filter_container(self, filter_handler, sample_context):
        """Test processing of filter container with multiple primitives."""
        filter_svg = '''
        <filter id="complex-filter" xmlns="http://www.w3.org/2000/svg">
            <feGaussianBlur stdDeviation="2" result="blur"/>
            <feOffset dx="3" dy="3" in="blur" result="offset"/>
            <feFlood flood-color="black" flood-opacity="0.3" result="flood"/>
            <feComposite operator="over" in="offset" in2="SourceGraphic"/>
        </filter>
        '''
        
        filter_elem = fromstring(filter_svg)
        
        result = filter_handler.process(filter_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'filter'
        assert 'filter_id' in result.processed_data
        assert result.processed_data['filter_id'] == 'complex-filter'
        assert 'primitives' in result.processed_data
        assert len(result.processed_data['primitives']) > 0
        assert 'combined_effect' in result.processed_data
    
    def test_process_unsupported_filter(self, filter_handler, sample_context):
        """Test processing of unsupported filter type."""
        unsupported_elem = Element('feUnsupportedFilter')
        
        result = filter_handler.process(unsupported_elem, sample_context)
        
        assert not result.success
        assert 'Unsupported filter type' in result.error_message
    
    def test_fallback_application(self, filter_handler, sample_context):
        """Test fallback application for supported filters."""
        # Create a blur element that will be processed normally
        blur_elem = Element('feGaussianBlur')
        blur_elem.set('stdDeviation', '2')
        
        # Test the fallback mechanism directly
        fallback_result = filter_handler._apply_filter_fallback(blur_elem, sample_context)
        
        assert fallback_result.success
        assert fallback_result.fallback_used
        assert 'blur(2px)' in fallback_result.processed_data['value']
    
    def test_color_parsing(self, filter_handler):
        """Test color parsing functionality."""
        # Test hex colors
        r, g, b, a = filter_handler._parse_color_to_rgba('#ff0000', 0.8)
        assert (r, g, b, a) == (255, 0, 0, 0.8)
        
        # Test short hex colors
        r, g, b, a = filter_handler._parse_color_to_rgba('#f0f')
        assert (r, g, b, a) == (255, 0, 255, 1.0)
        
        # Test RGB colors
        r, g, b, a = filter_handler._parse_color_to_rgba('rgb(128, 64, 192)')
        assert (r, g, b, a) == (128, 64, 192, 1.0)
        
        # Test named colors
        r, g, b, a = filter_handler._parse_color_to_rgba('red')
        assert (r, g, b, a) == (255, 0, 0, 1.0)
        
        # Test unknown color (defaults to black)
        r, g, b, a = filter_handler._parse_color_to_rgba('unknown-color')
        assert (r, g, b, a) == (0, 0, 0, 1.0)
    
    def test_css_filter_equivalents(self, filter_handler):
        """Test CSS filter equivalent generation."""
        assert filter_handler._get_css_filter_equivalent('saturate', 0.5) == 'saturate(0.5)'
        assert filter_handler._get_css_filter_equivalent('hueRotate', 90) == 'hue-rotate(90deg)'
        assert filter_handler._get_css_filter_equivalent('luminanceToAlpha', 1) == 'opacity(0)'
    
    def test_light_source_parsing(self, filter_handler):
        """Test light source parsing for lighting filters."""
        # Test distant light
        distant_light = Element('feDistantLight')
        distant_light.set('azimuth', '45')
        distant_light.set('elevation', '30')
        
        light_data = filter_handler._parse_light_source(distant_light)
        assert light_data['type'] == 'distant'
        assert light_data['azimuth'] == 45.0
        assert light_data['elevation'] == 30.0
        
        # Test point light
        point_light = Element('fePointLight')
        point_light.set('x', '10')
        point_light.set('y', '20')
        point_light.set('z', '30')
        
        light_data = filter_handler._parse_light_source(point_light)
        assert light_data['type'] == 'point'
        assert light_data['x'] == 10.0
        assert light_data['y'] == 20.0
        assert light_data['z'] == 30.0
        
        # Test spot light
        spot_light = Element('feSpotLight')
        spot_light.set('x', '5')
        spot_light.set('y', '10')
        spot_light.set('z', '15')
        spot_light.set('pointsAtX', '0')
        spot_light.set('pointsAtY', '0')
        spot_light.set('pointsAtZ', '0')
        
        light_data = filter_handler._parse_light_source(spot_light)
        assert light_data['type'] == 'spot'
        assert light_data['x'] == 5.0
        assert light_data['points_at_x'] == 0.0
    
    def test_diffuse_lighting(self, filter_handler, sample_context):
        """Test processing of diffuse lighting filter."""
        lighting_svg = '''
        <feDiffuseLighting surfaceScale="2" diffuseConstant="1.5" lighting-color="white" xmlns="http://www.w3.org/2000/svg">
            <feDistantLight azimuth="45" elevation="60"/>
        </feDiffuseLighting>
        '''
        
        lighting_elem = fromstring(lighting_svg)
        
        result = filter_handler.process(lighting_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feDiffuseLighting'
        assert result.processed_data['surface_scale'] == 2.0
        assert result.processed_data['diffuse_constant'] == 1.5
        assert result.processed_data['lighting_color'] == 'white'
        assert 'light_source' in result.processed_data
        assert result.processed_data['light_source']['type'] == 'distant'
    
    def test_specular_lighting(self, filter_handler, sample_context):
        """Test processing of specular lighting filter."""
        lighting_svg = '''
        <feSpecularLighting surfaceScale="1" specularConstant="2" specularExponent="3" xmlns="http://www.w3.org/2000/svg">
            <fePointLight x="10" y="20" z="30"/>
        </feSpecularLighting>
        '''
        
        lighting_elem = fromstring(lighting_svg)
        
        result = filter_handler.process(lighting_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'feSpecularLighting'
        assert result.processed_data['surface_scale'] == 1.0
        assert result.processed_data['specular_constant'] == 2.0
        assert result.processed_data['specular_exponent'] == 3.0
        assert 'light_source' in result.processed_data
        assert result.processed_data['light_source']['type'] == 'point'
    
    def test_get_supported_filters(self, filter_handler):
        """Test getting list of supported filters."""
        supported = filter_handler.get_supported_filters()
        
        assert isinstance(supported, list)
        assert len(supported) > 0
        assert 'feGaussianBlur' in supported
        assert 'feDropShadow' in supported
        assert 'feColorMatrix' in supported
    
    def test_get_fallback_filters(self, filter_handler):
        """Test getting fallback filter mappings."""
        fallbacks = filter_handler.get_fallback_filters()
        
        assert isinstance(fallbacks, dict)
        assert len(fallbacks) > 0
        assert fallbacks['feGaussianBlur'] == 'blur'
        assert fallbacks['feDropShadow'] == 'drop-shadow'
    
    def test_cache_management(self, filter_handler):
        """Test filter cache management."""
        # Add some data to cache
        filter_handler.filter_cache['test'] = 'data'
        filter_handler.processed_filters['test'] = 'result'
        
        assert len(filter_handler.filter_cache) == 1
        assert len(filter_handler.processed_filters) == 1
        
        # Clear cache
        filter_handler.clear_cache()
        
        assert len(filter_handler.filter_cache) == 0
        assert len(filter_handler.processed_filters) == 0
    
    def test_filter_combination(self, filter_handler):
        """Test combining multiple filter primitives."""
        # Create mock filter results
        blur_result = FilterResult(
            success=True,
            filter_type='feGaussianBlur',
            processed_data={'css_equivalent': 'blur(2px)'}
        )
        
        shadow_result = FilterResult(
            success=True,
            filter_type='feDropShadow',
            processed_data={'css_equivalent': 'drop-shadow(2px 2px 1px black)'},
            fallback_used=True
        )
        
        primitives = [blur_result, shadow_result]
        context = {'test': 'context'}
        
        combined = filter_handler._combine_filter_primitives(primitives, context)
        
        assert combined['primitive_count'] == 2
        assert len(combined['primitives']) == 2
        assert len(combined['css_filters']) == 2
        assert combined['fallbacks_used'] == True
        assert 'blur(2px)' in combined['combined_css']
        assert 'drop-shadow(2px 2px 1px black)' in combined['combined_css']


@pytest.mark.integration
class TestFilterHandlerIntegration:
    """Integration tests for filter handler with real SVG content."""
    
    @pytest.fixture
    def filter_handler(self):
        """Create filter handler instance."""
        return FilterHandler()
    
    @pytest.fixture
    def sample_context(self):
        """Create sample processing context."""
        return {
            'png_options': Mock(),
            'dpi': 300,
            'scale_factor': 1.0
        }
    
    def test_complex_filter_processing(self, filter_handler, sample_context):
        """Test processing of complex filter with multiple primitives."""
        complex_filter_svg = '''
        <filter id="complex-shadow" xmlns="http://www.w3.org/2000/svg">
            <feGaussianBlur in="SourceAlpha" stdDeviation="3" result="blur"/>
            <feOffset in="blur" dx="2" dy="2" result="offset"/>
            <feFlood flood-color="black" flood-opacity="0.5" result="flood"/>
            <feComposite in="flood" in2="offset" operator="in" result="shadow"/>
            <feComposite in="shadow" in2="SourceGraphic" operator="over"/>
        </filter>
        '''
        
        filter_elem = fromstring(complex_filter_svg)
        
        result = filter_handler.process(filter_elem, sample_context)
        
        assert result.success
        assert result.filter_type == 'filter'
        assert result.processed_data['filter_id'] == 'complex-shadow'
        
        # Check that all primitives were processed
        primitives = result.processed_data['primitives']
        assert len(primitives) == 5  # All 5 filter primitives
        
        # Check combined effect
        combined_effect = result.processed_data['combined_effect']
        assert combined_effect['primitive_count'] == 5
        assert not combined_effect['fallbacks_used']  # All should be supported
    
    def test_filter_with_fallbacks(self, filter_handler, sample_context):
        """Test processing of filter that requires fallbacks."""
        # Create a filter with some unsupported elements mixed in
        filter_with_unsupported = '''
        <filter id="mixed-filter" xmlns="http://www.w3.org/2000/svg">
            <feGaussianBlur stdDeviation="2" result="blur"/>
            <feUnsupportedFilter result="unsupported"/>
            <feDropShadow dx="1" dy="1" stdDeviation="1"/>
        </filter>
        '''
        
        filter_elem = fromstring(filter_with_unsupported)
        
        result = filter_handler.process(filter_elem, sample_context)
        
        # Should still succeed with supported primitives
        assert result.success
        assert result.filter_type == 'filter'
        
        # Should have processed the supported primitives
        primitives = result.processed_data['primitives']
        assert len(primitives) == 2  # Only the supported ones
        
        # Check that we have blur and drop shadow
        primitive_types = [p.filter_type for p in primitives]
        assert 'feGaussianBlur' in primitive_types
        assert 'feDropShadow' in primitive_types