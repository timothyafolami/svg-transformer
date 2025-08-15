"""Filter effects handler for SVG transformations."""

import re
from typing import Dict, List, Optional, Tuple, Any, Union
from xml.etree.ElementTree import Element
from dataclasses import dataclass

from ..core.interfaces import FeatureHandler
from ..models.results import FilterResult
from ..exceptions import FilterError


@dataclass
class FilterEffect:
    """Represents a single filter effect."""
    
    filter_type: str
    element: Element
    parameters: Dict[str, Any]
    fallback_available: bool = False
    
    def get_parameter(self, name: str, default: Any = None) -> Any:
        """Get a filter parameter value."""
        return self.parameters.get(name, default)


class FilterHandler(FeatureHandler):
    """Handler for SVG filter effects with Cairo-based rendering support."""
    
    # Supported filter primitives
    SUPPORTED_FILTERS = {
        'feGaussianBlur', 'feDropShadow', 'feOffset', 'feFlood', 'feColorMatrix',
        'feMorphology', 'feConvolveMatrix', 'feComposite', 'feBlend', 'feImage',
        'feTurbulence', 'feDisplacementMap', 'feDiffuseLighting', 'feSpecularLighting'
    }
    
    # Filters that have reliable fallbacks
    FALLBACK_FILTERS = {
        'feGaussianBlur': 'blur',
        'feDropShadow': 'drop-shadow', 
        'feOffset': 'translate',
        'feColorMatrix': 'color-adjustment',
        'feMorphology': 'outline',
        'feFlood': 'solid-color'
    }
    
    def __init__(self):
        """Initialize filter handler."""
        self.processed_filters = {}
        self.filter_cache = {}
        
    def can_handle(self, element: Element) -> bool:
        """Check if handler can process the given filter element.
        
        Args:
            element: SVG filter element to check
            
        Returns:
            True if handler can process element
        """
        if element.tag.endswith('filter'):
            return True
            
        # Check for filter primitives
        tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        return tag_name in self.SUPPORTED_FILTERS
    
    def process(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process SVG filter element with given context.
        
        Args:
            element: SVG filter element to process
            context: Processing context and parameters
            
        Returns:
            FilterResult with processing outcome
        """
        try:
            tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
            
            if tag_name == 'filter':
                return self._process_filter_container(element, context)
            elif tag_name in self.SUPPORTED_FILTERS:
                return self._process_filter_primitive(element, context)
            else:
                return FilterResult(
                    success=False,
                    filter_type=tag_name,
                    error_message=f"Unsupported filter type: {tag_name}"
                )
                
        except Exception as e:
            return FilterResult(
                success=False,
                filter_type=tag_name if 'tag_name' in locals() else 'unknown',
                error_message=f"Filter processing failed: {e}"
            )
    
    def _process_filter_container(self, filter_element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process a filter container element.
        
        Args:
            filter_element: The <filter> element
            context: Processing context
            
        Returns:
            FilterResult for the entire filter
        """
        filter_id = filter_element.get('id', 'unnamed')
        
        # Extract filter primitives
        primitives = []
        for child in filter_element:
            child_tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
            if child_tag in self.SUPPORTED_FILTERS:
                primitive_result = self._process_filter_primitive(child, context)
                if primitive_result.success:
                    primitives.append(primitive_result)
                else:
                    # Try fallback for failed primitive
                    fallback_result = self._apply_filter_fallback(child, context)
                    if fallback_result.success:
                        primitives.append(fallback_result)
        
        # Generate combined filter effect
        if primitives:
            combined_effect = self._combine_filter_primitives(primitives, context)
            return FilterResult(
                success=True,
                filter_type='filter',
                processed_data={
                    'filter_id': filter_id,
                    'primitives': primitives,
                    'combined_effect': combined_effect
                }
            )
        else:
            return FilterResult(
                success=False,
                filter_type='filter',
                error_message=f"No supported primitives found in filter {filter_id}"
            )
    
    def _process_filter_primitive(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process a single filter primitive.
        
        Args:
            element: Filter primitive element
            context: Processing context
            
        Returns:
            FilterResult for the primitive
        """
        tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        
        # Dispatch to specific handler
        handler_map = {
            'feGaussianBlur': self._process_gaussian_blur,
            'feDropShadow': self._process_drop_shadow,
            'feOffset': self._process_offset,
            'feFlood': self._process_flood,
            'feColorMatrix': self._process_color_matrix,
            'feMorphology': self._process_morphology,
            'feConvolveMatrix': self._process_convolve_matrix,
            'feComposite': self._process_composite,
            'feBlend': self._process_blend,
            'feImage': self._process_image,
            'feTurbulence': self._process_turbulence,
            'feDisplacementMap': self._process_displacement_map,
            'feDiffuseLighting': self._process_diffuse_lighting,
            'feSpecularLighting': self._process_specular_lighting
        }
        
        handler = handler_map.get(tag_name)
        if handler:
            return handler(element, context)
        else:
            return FilterResult(
                success=False,
                filter_type=tag_name,
                error_message=f"No handler for filter primitive: {tag_name}"
            )
    
    def _process_gaussian_blur(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feGaussianBlur filter.
        
        Args:
            element: feGaussianBlur element
            context: Processing context
            
        Returns:
            FilterResult with blur parameters
        """
        try:
            std_deviation = element.get('stdDeviation', '0')
            
            # Parse stdDeviation (can be one or two values)
            if ' ' in std_deviation:
                std_x, std_y = map(float, std_deviation.split()[:2])
            else:
                std_x = std_y = float(std_deviation)
            
            # Get input source
            input_source = element.get('in', 'SourceGraphic')
            result_name = element.get('result', f'blur_{id(element)}')
            
            # Format blur value as integer if it's a whole number
            blur_value = max(std_x, std_y)
            formatted_blur = int(blur_value) if blur_value == int(blur_value) else blur_value
            
            blur_params = {
                'std_x': std_x,
                'std_y': std_y,
                'input': input_source,
                'result': result_name,
                'css_equivalent': f'blur({formatted_blur}px)'
            }
            
            return FilterResult(
                success=True,
                filter_type='feGaussianBlur',
                processed_data=blur_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feGaussianBlur',
                error_message=f"Invalid blur parameters: {e}"
            )
    
    def _process_drop_shadow(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feDropShadow filter.
        
        Args:
            element: feDropShadow element
            context: Processing context
            
        Returns:
            FilterResult with drop shadow parameters
        """
        try:
            dx = float(element.get('dx', '0'))
            dy = float(element.get('dy', '0'))
            std_deviation = float(element.get('stdDeviation', '0'))
            flood_color = element.get('flood-color', 'black')
            flood_opacity = float(element.get('flood-opacity', '1'))
            
            shadow_params = {
                'dx': dx,
                'dy': dy,
                'blur': std_deviation,
                'color': flood_color,
                'opacity': flood_opacity,
                'input': element.get('in', 'SourceGraphic'),
                'result': element.get('result', f'shadow_{id(element)}'),
                'css_equivalent': f'drop-shadow({dx}px {dy}px {std_deviation}px {flood_color})'
            }
            
            return FilterResult(
                success=True,
                filter_type='feDropShadow',
                processed_data=shadow_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feDropShadow',
                error_message=f"Invalid drop shadow parameters: {e}"
            )
    
    def _process_offset(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feOffset filter.
        
        Args:
            element: feOffset element
            context: Processing context
            
        Returns:
            FilterResult with offset parameters
        """
        try:
            dx = float(element.get('dx', '0'))
            dy = float(element.get('dy', '0'))
            
            offset_params = {
                'dx': dx,
                'dy': dy,
                'input': element.get('in', 'SourceGraphic'),
                'result': element.get('result', f'offset_{id(element)}'),
                'transform_equivalent': f'translate({dx}, {dy})'
            }
            
            return FilterResult(
                success=True,
                filter_type='feOffset',
                processed_data=offset_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feOffset',
                error_message=f"Invalid offset parameters: {e}"
            )
    
    def _process_flood(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feFlood filter.
        
        Args:
            element: feFlood element
            context: Processing context
            
        Returns:
            FilterResult with flood parameters
        """
        flood_color = element.get('flood-color', 'black')
        flood_opacity = float(element.get('flood-opacity', '1'))
        
        flood_params = {
            'color': flood_color,
            'opacity': flood_opacity,
            'result': element.get('result', f'flood_{id(element)}'),
            'rgba_equivalent': self._parse_color_to_rgba(flood_color, flood_opacity)
        }
        
        return FilterResult(
            success=True,
            filter_type='feFlood',
            processed_data=flood_params
        )
    
    def _process_color_matrix(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feColorMatrix filter.
        
        Args:
            element: feColorMatrix element
            context: Processing context
            
        Returns:
            FilterResult with color matrix parameters
        """
        try:
            matrix_type = element.get('type', 'matrix')
            values = element.get('values', '')
            
            if matrix_type == 'matrix':
                # Parse 4x5 matrix values
                matrix_values = list(map(float, values.split()))
                if len(matrix_values) != 20:
                    raise ValueError(f"Color matrix requires 20 values, got {len(matrix_values)}")
                
                matrix_params = {
                    'type': 'matrix',
                    'values': matrix_values,
                    'input': element.get('in', 'SourceGraphic'),
                    'result': element.get('result', f'colormatrix_{id(element)}')
                }
                
            elif matrix_type in ['saturate', 'hueRotate', 'luminanceToAlpha']:
                value = float(values) if values else 1.0
                matrix_params = {
                    'type': matrix_type,
                    'value': value,
                    'input': element.get('in', 'SourceGraphic'),
                    'result': element.get('result', f'colormatrix_{id(element)}'),
                    'css_equivalent': self._get_css_filter_equivalent(matrix_type, value)
                }
            else:
                raise ValueError(f"Unsupported color matrix type: {matrix_type}")
            
            return FilterResult(
                success=True,
                filter_type='feColorMatrix',
                processed_data=matrix_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feColorMatrix',
                error_message=f"Invalid color matrix parameters: {e}"
            )    

    def _process_morphology(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feMorphology filter.
        
        Args:
            element: feMorphology element
            context: Processing context
            
        Returns:
            FilterResult with morphology parameters
        """
        try:
            operator = element.get('operator', 'erode')
            radius = element.get('radius', '0')
            
            # Parse radius (can be one or two values)
            if ' ' in radius:
                radius_x, radius_y = map(float, radius.split()[:2])
            else:
                radius_x = radius_y = float(radius)
            
            morphology_params = {
                'operator': operator,
                'radius_x': radius_x,
                'radius_y': radius_y,
                'input': element.get('in', 'SourceGraphic'),
                'result': element.get('result', f'morphology_{id(element)}')
            }
            
            return FilterResult(
                success=True,
                filter_type='feMorphology',
                processed_data=morphology_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feMorphology',
                error_message=f"Invalid morphology parameters: {e}"
            )
    
    def _process_convolve_matrix(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feConvolveMatrix filter.
        
        Args:
            element: feConvolveMatrix element
            context: Processing context
            
        Returns:
            FilterResult with convolution parameters
        """
        try:
            order = element.get('order', '3')
            kernel_matrix = element.get('kernelMatrix', '')
            
            # Parse order
            if ' ' in order:
                order_x, order_y = map(int, order.split()[:2])
            else:
                order_x = order_y = int(order)
            
            # Parse kernel matrix
            kernel_values = list(map(float, kernel_matrix.split()))
            expected_size = order_x * order_y
            
            if len(kernel_values) != expected_size:
                raise ValueError(f"Kernel matrix size mismatch: expected {expected_size}, got {len(kernel_values)}")
            
            convolve_params = {
                'order_x': order_x,
                'order_y': order_y,
                'kernel_matrix': kernel_values,
                'divisor': float(element.get('divisor', '1')),
                'bias': float(element.get('bias', '0')),
                'edge_mode': element.get('edgeMode', 'duplicate'),
                'input': element.get('in', 'SourceGraphic'),
                'result': element.get('result', f'convolve_{id(element)}')
            }
            
            return FilterResult(
                success=True,
                filter_type='feConvolveMatrix',
                processed_data=convolve_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feConvolveMatrix',
                error_message=f"Invalid convolution parameters: {e}"
            )
    
    def _process_composite(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feComposite filter.
        
        Args:
            element: feComposite element
            context: Processing context
            
        Returns:
            FilterResult with composite parameters
        """
        operator = element.get('operator', 'over')
        
        composite_params = {
            'operator': operator,
            'input': element.get('in', 'SourceGraphic'),
            'input2': element.get('in2', 'SourceGraphic'),
            'result': element.get('result', f'composite_{id(element)}')
        }
        
        # Add arithmetic parameters if needed
        if operator == 'arithmetic':
            composite_params.update({
                'k1': float(element.get('k1', '0')),
                'k2': float(element.get('k2', '0')),
                'k3': float(element.get('k3', '0')),
                'k4': float(element.get('k4', '0'))
            })
        
        return FilterResult(
            success=True,
            filter_type='feComposite',
            processed_data=composite_params
        )
    
    def _process_blend(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feBlend filter.
        
        Args:
            element: feBlend element
            context: Processing context
            
        Returns:
            FilterResult with blend parameters
        """
        blend_mode = element.get('mode', 'normal')
        
        blend_params = {
            'mode': blend_mode,
            'input': element.get('in', 'SourceGraphic'),
            'input2': element.get('in2', 'SourceGraphic'),
            'result': element.get('result', f'blend_{id(element)}'),
            'css_equivalent': f'mix-blend-mode: {blend_mode}'
        }
        
        return FilterResult(
            success=True,
            filter_type='feBlend',
            processed_data=blend_params
        )
    
    def _process_image(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feImage filter.
        
        Args:
            element: feImage element
            context: Processing context
            
        Returns:
            FilterResult with image parameters
        """
        href = element.get('href') or element.get('{http://www.w3.org/1999/xlink}href', '')
        
        image_params = {
            'href': href,
            'result': element.get('result', f'image_{id(element)}'),
            'preserve_aspect_ratio': element.get('preserveAspectRatio', 'xMidYMid meet')
        }
        
        return FilterResult(
            success=True,
            filter_type='feImage',
            processed_data=image_params
        )
    
    def _process_turbulence(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feTurbulence filter.
        
        Args:
            element: feTurbulence element
            context: Processing context
            
        Returns:
            FilterResult with turbulence parameters
        """
        try:
            base_frequency = element.get('baseFrequency', '0')
            
            # Parse base frequency (can be one or two values)
            if ' ' in base_frequency:
                freq_x, freq_y = map(float, base_frequency.split()[:2])
            else:
                freq_x = freq_y = float(base_frequency)
            
            turbulence_params = {
                'base_frequency_x': freq_x,
                'base_frequency_y': freq_y,
                'num_octaves': int(element.get('numOctaves', '1')),
                'seed': int(element.get('seed', '0')),
                'stitch_tiles': element.get('stitchTiles', 'noStitch'),
                'type': element.get('type', 'turbulence'),
                'result': element.get('result', f'turbulence_{id(element)}')
            }
            
            return FilterResult(
                success=True,
                filter_type='feTurbulence',
                processed_data=turbulence_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feTurbulence',
                error_message=f"Invalid turbulence parameters: {e}"
            )
    
    def _process_displacement_map(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feDisplacementMap filter.
        
        Args:
            element: feDisplacementMap element
            context: Processing context
            
        Returns:
            FilterResult with displacement parameters
        """
        try:
            scale = float(element.get('scale', '0'))
            
            displacement_params = {
                'scale': scale,
                'x_channel_selector': element.get('xChannelSelector', 'A'),
                'y_channel_selector': element.get('yChannelSelector', 'A'),
                'input': element.get('in', 'SourceGraphic'),
                'input2': element.get('in2', 'SourceGraphic'),
                'result': element.get('result', f'displacement_{id(element)}')
            }
            
            return FilterResult(
                success=True,
                filter_type='feDisplacementMap',
                processed_data=displacement_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feDisplacementMap',
                error_message=f"Invalid displacement parameters: {e}"
            )
    
    def _process_diffuse_lighting(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feDiffuseLighting filter.
        
        Args:
            element: feDiffuseLighting element
            context: Processing context
            
        Returns:
            FilterResult with diffuse lighting parameters
        """
        try:
            lighting_params = {
                'surface_scale': float(element.get('surfaceScale', '1')),
                'diffuse_constant': float(element.get('diffuseConstant', '1')),
                'lighting_color': element.get('lighting-color', 'white'),
                'input': element.get('in', 'SourceGraphic'),
                'result': element.get('result', f'diffuse_{id(element)}')
            }
            
            # Find light source
            light_source = None
            for child in element:
                child_tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
                if child_tag in ['feDistantLight', 'fePointLight', 'feSpotLight']:
                    light_source = self._parse_light_source(child)
                    break
            
            if light_source:
                lighting_params['light_source'] = light_source
            
            return FilterResult(
                success=True,
                filter_type='feDiffuseLighting',
                processed_data=lighting_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feDiffuseLighting',
                error_message=f"Invalid diffuse lighting parameters: {e}"
            )
    
    def _process_specular_lighting(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Process feSpecularLighting filter.
        
        Args:
            element: feSpecularLighting element
            context: Processing context
            
        Returns:
            FilterResult with specular lighting parameters
        """
        try:
            lighting_params = {
                'surface_scale': float(element.get('surfaceScale', '1')),
                'specular_constant': float(element.get('specularConstant', '1')),
                'specular_exponent': float(element.get('specularExponent', '1')),
                'lighting_color': element.get('lighting-color', 'white'),
                'input': element.get('in', 'SourceGraphic'),
                'result': element.get('result', f'specular_{id(element)}')
            }
            
            # Find light source
            light_source = None
            for child in element:
                child_tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
                if child_tag in ['feDistantLight', 'fePointLight', 'feSpotLight']:
                    light_source = self._parse_light_source(child)
                    break
            
            if light_source:
                lighting_params['light_source'] = light_source
            
            return FilterResult(
                success=True,
                filter_type='feSpecularLighting',
                processed_data=lighting_params
            )
            
        except (ValueError, TypeError) as e:
            return FilterResult(
                success=False,
                filter_type='feSpecularLighting',
                error_message=f"Invalid specular lighting parameters: {e}"
            )
    
    def _parse_light_source(self, light_element: Element) -> Dict[str, Any]:
        """Parse light source element.
        
        Args:
            light_element: Light source element
            
        Returns:
            Dictionary with light source parameters
        """
        tag_name = light_element.tag.split('}')[-1] if '}' in light_element.tag else light_element.tag
        
        if tag_name == 'feDistantLight':
            return {
                'type': 'distant',
                'azimuth': float(light_element.get('azimuth', '0')),
                'elevation': float(light_element.get('elevation', '0'))
            }
        elif tag_name == 'fePointLight':
            return {
                'type': 'point',
                'x': float(light_element.get('x', '0')),
                'y': float(light_element.get('y', '0')),
                'z': float(light_element.get('z', '0'))
            }
        elif tag_name == 'feSpotLight':
            return {
                'type': 'spot',
                'x': float(light_element.get('x', '0')),
                'y': float(light_element.get('y', '0')),
                'z': float(light_element.get('z', '0')),
                'points_at_x': float(light_element.get('pointsAtX', '0')),
                'points_at_y': float(light_element.get('pointsAtY', '0')),
                'points_at_z': float(light_element.get('pointsAtZ', '0')),
                'specular_exponent': float(light_element.get('specularExponent', '1')),
                'limiting_cone_angle': float(light_element.get('limitingConeAngle', '90'))
            }
        else:
            return {'type': 'unknown'}
    
    def _apply_filter_fallback(self, element: Element, context: Dict[str, Any]) -> FilterResult:
        """Apply fallback rendering for unsupported filters.
        
        Args:
            element: Filter element that failed processing
            context: Processing context
            
        Returns:
            FilterResult with fallback implementation
        """
        tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        fallback_type = self.FALLBACK_FILTERS.get(tag_name)
        
        if not fallback_type:
            return FilterResult(
                success=False,
                filter_type=tag_name,
                error_message=f"No fallback available for {tag_name}"
            )
        
        # Generate simplified fallback
        fallback_params = self._generate_fallback_params(element, fallback_type)
        
        return FilterResult(
            success=True,
            filter_type=tag_name,
            processed_data=fallback_params,
            fallback_used=True
        )
    
    def _generate_fallback_params(self, element: Element, fallback_type: str) -> Dict[str, Any]:
        """Generate fallback parameters for a filter.
        
        Args:
            element: Original filter element
            fallback_type: Type of fallback to generate
            
        Returns:
            Dictionary with fallback parameters
        """
        tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        
        if fallback_type == 'blur' and tag_name == 'feGaussianBlur':
            std_dev = element.get('stdDeviation', '0')
            blur_value = float(std_dev.split()[0]) if std_dev else 0
            # Format as integer if it's a whole number, otherwise as float
            formatted_blur = int(blur_value) if blur_value == int(blur_value) else blur_value
            return {
                'type': 'css_blur',
                'value': f'blur({formatted_blur}px)',
                'original_filter': tag_name
            }
        
        elif fallback_type == 'drop-shadow' and tag_name == 'feDropShadow':
            dx = element.get('dx', '0')
            dy = element.get('dy', '0')
            std_dev = element.get('stdDeviation', '0')
            color = element.get('flood-color', 'black')
            return {
                'type': 'css_drop_shadow',
                'value': f'drop-shadow({dx}px {dy}px {std_dev}px {color})',
                'original_filter': tag_name
            }
        
        elif fallback_type == 'translate' and tag_name == 'feOffset':
            dx = element.get('dx', '0')
            dy = element.get('dy', '0')
            return {
                'type': 'transform_translate',
                'value': f'translate({dx}px, {dy}px)',
                'original_filter': tag_name
            }
        
        else:
            return {
                'type': 'generic_fallback',
                'fallback_type': fallback_type,
                'original_filter': tag_name,
                'note': 'Simplified rendering applied'
            }
    
    def _combine_filter_primitives(self, primitives: List[FilterResult], context: Dict[str, Any]) -> Dict[str, Any]:
        """Combine multiple filter primitives into a single effect.
        
        Args:
            primitives: List of processed filter primitives
            context: Processing context
            
        Returns:
            Dictionary with combined filter effect
        """
        combined = {
            'primitive_count': len(primitives),
            'primitives': [p.processed_data for p in primitives],
            'css_filters': [],
            'cairo_operations': [],
            'fallbacks_used': any(p.fallback_used for p in primitives)
        }
        
        # Extract CSS-compatible filters
        for primitive in primitives:
            if primitive.processed_data and 'css_equivalent' in primitive.processed_data:
                combined['css_filters'].append(primitive.processed_data['css_equivalent'])
        
        # Generate combined CSS filter string
        if combined['css_filters']:
            combined['combined_css'] = ' '.join(combined['css_filters'])
        
        return combined
    
    def _parse_color_to_rgba(self, color: str, opacity: float = 1.0) -> Tuple[int, int, int, float]:
        """Parse color string to RGBA values.
        
        Args:
            color: Color string (hex, rgb, named color)
            opacity: Opacity value (0-1)
            
        Returns:
            Tuple of (r, g, b, a) values
        """
        # Handle hex colors
        if color.startswith('#'):
            hex_color = color[1:]
            if len(hex_color) == 3:
                hex_color = ''.join([c*2 for c in hex_color])
            if len(hex_color) == 6:
                r = int(hex_color[0:2], 16)
                g = int(hex_color[2:4], 16)
                b = int(hex_color[4:6], 16)
                return (r, g, b, opacity)
        
        # Handle rgb() colors
        if color.startswith('rgb('):
            rgb_match = re.match(r'rgb\((\d+),\s*(\d+),\s*(\d+)\)', color)
            if rgb_match:
                r, g, b = map(int, rgb_match.groups())
                return (r, g, b, opacity)
        
        # Handle named colors (basic set)
        named_colors = {
            'black': (0, 0, 0),
            'white': (255, 255, 255),
            'red': (255, 0, 0),
            'green': (0, 128, 0),
            'blue': (0, 0, 255),
            'yellow': (255, 255, 0),
            'cyan': (0, 255, 255),
            'magenta': (255, 0, 255),
            'gray': (128, 128, 128),
            'grey': (128, 128, 128)
        }
        
        if color.lower() in named_colors:
            r, g, b = named_colors[color.lower()]
            return (r, g, b, opacity)
        
        # Default to black
        return (0, 0, 0, opacity)
    
    def _get_css_filter_equivalent(self, matrix_type: str, value: float) -> str:
        """Get CSS filter equivalent for color matrix operations.
        
        Args:
            matrix_type: Type of color matrix operation
            value: Operation value
            
        Returns:
            CSS filter string
        """
        # Format value as integer if it's a whole number, otherwise as float
        formatted_value = int(value) if value == int(value) else value
        
        if matrix_type == 'saturate':
            return f'saturate({formatted_value})'
        elif matrix_type == 'hueRotate':
            return f'hue-rotate({formatted_value}deg)'
        elif matrix_type == 'luminanceToAlpha':
            return 'opacity(0)'  # Simplified fallback
        else:
            return f'{matrix_type}({formatted_value})'
    
    def get_supported_filters(self) -> List[str]:
        """Get list of supported filter types.
        
        Returns:
            List of supported filter primitive names
        """
        return list(self.SUPPORTED_FILTERS)
    
    def get_fallback_filters(self) -> Dict[str, str]:
        """Get mapping of filters to their fallback types.
        
        Returns:
            Dictionary mapping filter names to fallback types
        """
        return self.FALLBACK_FILTERS.copy()
    
    def clear_cache(self) -> None:
        """Clear the filter processing cache."""
        self.filter_cache.clear()
        self.processed_filters.clear()