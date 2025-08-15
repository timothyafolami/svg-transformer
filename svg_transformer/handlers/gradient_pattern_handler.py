"""Gradient and pattern handler for SVG transformations."""

import re
import math
from typing import Dict, List, Optional, Tuple, Any, Union
from xml.etree.ElementTree import Element
from dataclasses import dataclass

from ..core.interfaces import FeatureHandler
from ..models.results import GradientResult, PatternResult
from ..exceptions import FilterError


@dataclass
class GradientStop:
    """Represents a single gradient stop."""
    
    offset: float
    color: str
    opacity: float = 1.0
    
    def to_rgba(self) -> Tuple[float, float, float, float]:
        """Convert color to RGBA tuple."""
        return (*self._parse_color_to_rgb(self.color), self.opacity)
    
    def _parse_color_to_rgb(self, color: str) -> Tuple[float, float, float]:
        """Parse color string to RGB tuple (0-1 range)."""
        color = color.strip().lower()
        
        # Handle hex colors
        if color.startswith('#'):
            hex_color = color[1:]
            if len(hex_color) == 3:
                hex_color = ''.join([c*2 for c in hex_color])
            if len(hex_color) == 6:
                r = int(hex_color[0:2], 16) / 255.0
                g = int(hex_color[2:4], 16) / 255.0
                b = int(hex_color[4:6], 16) / 255.0
                return (r, g, b)
        
        # Handle rgb() colors
        rgb_match = re.match(r'rgb\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)', color)
        if rgb_match:
            r, g, b = map(int, rgb_match.groups())
            return (r/255.0, g/255.0, b/255.0)
        
        # Handle named colors (basic set)
        named_colors = {
            'black': (0, 0, 0), 'white': (1, 1, 1), 'red': (1, 0, 0),
            'green': (0, 1, 0), 'blue': (0, 0, 1), 'yellow': (1, 1, 0),
            'cyan': (0, 1, 1), 'magenta': (1, 0, 1), 'gray': (0.5, 0.5, 0.5),
            'grey': (0.5, 0.5, 0.5), 'orange': (1, 0.65, 0), 'purple': (0.5, 0, 0.5)
        }
        
        if color in named_colors:
            return named_colors[color]
        
        # Default to black if parsing fails
        return (0, 0, 0)


class GradientPatternHandler(FeatureHandler):
    """Handler for SVG gradients and patterns with Cairo-based rendering support."""
    
    # Supported gradient types
    SUPPORTED_GRADIENTS = {'linearGradient', 'radialGradient'}
    
    # Supported pattern types
    SUPPORTED_PATTERNS = {'pattern'}
    
    def __init__(self):
        """Initialize gradient pattern handler."""
        self.processed_gradients = {}
        self.processed_patterns = {}
        self.gradient_cache = {}
        self.pattern_cache = {}
        
    def can_handle(self, element: Element) -> bool:
        """Check if handler can process the given gradient/pattern element."""
        tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        return tag_name in self.SUPPORTED_GRADIENTS or tag_name in self.SUPPORTED_PATTERNS
    
    def process(self, element: Element, context: Dict[str, Any]) -> Union[GradientResult, PatternResult]:
        """Process SVG gradient or pattern element with given context."""
        try:
            tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
            
            if tag_name in self.SUPPORTED_GRADIENTS:
                return self._process_gradient(element, context)
            elif tag_name in self.SUPPORTED_PATTERNS:
                return self._process_pattern(element, context)
            else:
                return GradientResult(
                    success=False,
                    gradient_type='unknown',
                    error_message=f"Unsupported gradient/pattern type: {tag_name}"
                )
                
        except Exception as e:
            return GradientResult(
                success=False,
                gradient_type=tag_name if 'tag_name' in locals() else 'unknown',
                error_message=f"Gradient/pattern processing failed: {e}"
            )
    
    def _process_gradient(self, element: Element, context: Dict[str, Any]) -> GradientResult:
        """Process a gradient element."""
        tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        gradient_id = element.get('id', f'gradient_{id(element)}')
        
        # Check cache first
        cache_key = f"{gradient_id}_{hash(str(element.attrib))}"
        if cache_key in self.gradient_cache:
            return self.gradient_cache[cache_key]
        
        try:
            if tag_name == 'linearGradient':
                result = self._process_linear_gradient(element, context)
            elif tag_name == 'radialGradient':
                result = self._process_radial_gradient(element, context)
            else:
                result = GradientResult(
                    success=False,
                    gradient_type=tag_name,
                    error_message=f"Unknown gradient type: {tag_name}"
                )
            
            # Cache successful results
            if result.success:
                self.gradient_cache[cache_key] = result
                self.processed_gradients[gradient_id] = result
            
            return result
            
        except Exception as e:
            return GradientResult(
                success=False,
                gradient_type=tag_name,
                error_message=f"Gradient processing failed: {e}"
            )
    
    def _process_linear_gradient(self, element: Element, context: Dict[str, Any]) -> GradientResult:
        """Process a linear gradient element."""
        gradient_id = element.get('id', f'linear_{id(element)}')
        
        # Parse gradient coordinates
        x1 = self._parse_coordinate(element.get('x1', '0%'))
        y1 = self._parse_coordinate(element.get('y1', '0%'))
        x2 = self._parse_coordinate(element.get('x2', '100%'))
        y2 = self._parse_coordinate(element.get('y2', '0%'))
        
        # Parse gradient units
        gradient_units = element.get('gradientUnits', 'objectBoundingBox')
        
        # Parse gradient transform
        gradient_transform = element.get('gradientTransform', '')
        
        # Parse gradient stops
        stops = self._parse_gradient_stops(element)
        
        if not stops:
            return GradientResult(
                success=False,
                gradient_type='linear',
                error_message="No gradient stops found"
            )
        
        gradient_params = {
            'id': gradient_id,
            'type': 'linear',
            'coordinates': {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2},
            'units': gradient_units,
            'transform': gradient_transform,
            'stops': stops,
            'css_equivalent': self._generate_css_linear_gradient(x1, y1, x2, y2, stops)
        }
        
        return GradientResult(
            success=True,
            gradient_type='linear',
            processed_data=gradient_params,
            stops_count=len(stops)
        )
    
    def _process_radial_gradient(self, element: Element, context: Dict[str, Any]) -> GradientResult:
        """Process a radial gradient element."""
        gradient_id = element.get('id', f'radial_{id(element)}')
        
        # Parse gradient coordinates and radius
        cx = self._parse_coordinate(element.get('cx', '50%'))
        cy = self._parse_coordinate(element.get('cy', '50%'))
        r = self._parse_coordinate(element.get('r', '50%'))
        fx = self._parse_coordinate(element.get('fx', str(cx)))
        fy = self._parse_coordinate(element.get('fy', str(cy)))
        
        # Parse gradient units
        gradient_units = element.get('gradientUnits', 'objectBoundingBox')
        
        # Parse gradient transform
        gradient_transform = element.get('gradientTransform', '')
        
        # Parse gradient stops
        stops = self._parse_gradient_stops(element)
        
        if not stops:
            return GradientResult(
                success=False,
                gradient_type='radial',
                error_message="No gradient stops found"
            )
        
        gradient_params = {
            'id': gradient_id,
            'type': 'radial',
            'coordinates': {'cx': cx, 'cy': cy, 'r': r, 'fx': fx, 'fy': fy},
            'units': gradient_units,
            'transform': gradient_transform,
            'stops': stops,
            'css_equivalent': self._generate_css_radial_gradient(cx, cy, r, stops)
        }
        
        return GradientResult(
            success=True,
            gradient_type='radial',
            processed_data=gradient_params,
            stops_count=len(stops)
        )
    
    def _process_pattern(self, element: Element, context: Dict[str, Any]) -> PatternResult:
        """Process a pattern element."""
        pattern_id = element.get('id', f'pattern_{id(element)}')
        
        # Check cache first
        cache_key = f"{pattern_id}_{hash(str(element.attrib))}"
        if cache_key in self.pattern_cache:
            return self.pattern_cache[cache_key]
        
        try:
            # Parse pattern dimensions
            x = self._parse_coordinate(element.get('x', '0'))
            y = self._parse_coordinate(element.get('y', '0'))
            width = self._parse_coordinate(element.get('width', '0'))
            height = self._parse_coordinate(element.get('height', '0'))
            
            # Parse pattern units
            pattern_units = element.get('patternUnits', 'objectBoundingBox')
            pattern_content_units = element.get('patternContentUnits', 'userSpaceOnUse')
            
            # Parse pattern transform
            pattern_transform = element.get('patternTransform', '')
            
            # Parse viewBox if present
            view_box = element.get('viewBox', '')
            
            # Parse preserve aspect ratio
            preserve_aspect_ratio = element.get('preserveAspectRatio', 'xMidYMid meet')
            
            # Extract pattern content (child elements)
            pattern_content = []
            for child in element:
                child_info = {
                    'tag': child.tag.split('}')[-1] if '}' in child.tag else child.tag,
                    'attributes': dict(child.attrib),
                    'text': child.text
                }
                pattern_content.append(child_info)
            
            pattern_params = {
                'id': pattern_id,
                'type': 'pattern',
                'dimensions': {'x': x, 'y': y, 'width': width, 'height': height},
                'units': pattern_units,
                'content_units': pattern_content_units,
                'transform': pattern_transform,
                'view_box': view_box,
                'preserve_aspect_ratio': preserve_aspect_ratio,
                'content': pattern_content,
                'has_transforms': bool(pattern_transform)
            }
            
            result = PatternResult(
                success=True,
                pattern_type='pattern',
                processed_data=pattern_params,
                has_transforms=bool(pattern_transform)
            )
            
            # Cache successful results
            self.pattern_cache[cache_key] = result
            self.processed_patterns[pattern_id] = result
            
            return result
            
        except Exception as e:
            return PatternResult(
                success=False,
                pattern_type='pattern',
                error_message=f"Pattern processing failed: {e}"
            )
    
    def _parse_gradient_stops(self, gradient_element: Element) -> List[GradientStop]:
        """Parse gradient stops from gradient element."""
        stops = []
        
        for child in gradient_element:
            child_tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
            if child_tag == 'stop':
                try:
                    # Parse offset
                    offset_str = child.get('offset', '0')
                    if offset_str.endswith('%'):
                        offset = float(offset_str[:-1]) / 100.0
                    else:
                        offset = float(offset_str)
                    
                    # Parse stop color
                    stop_color = child.get('stop-color', 'black')
                    
                    # Parse stop opacity
                    stop_opacity = float(child.get('stop-opacity', '1'))
                    
                    # Handle style attribute
                    style = child.get('style', '')
                    if style:
                        style_props = self._parse_style_string(style)
                        if 'stop-color' in style_props:
                            stop_color = style_props['stop-color']
                        if 'stop-opacity' in style_props:
                            stop_opacity = float(style_props['stop-opacity'])
                    
                    stops.append(GradientStop(
                        offset=offset,
                        color=stop_color,
                        opacity=stop_opacity
                    ))
                    
                except (ValueError, TypeError) as e:
                    # Skip invalid stops but continue processing
                    continue
        
        # Sort stops by offset
        stops.sort(key=lambda s: s.offset)
        
        # Ensure we have at least two stops for a valid gradient
        if len(stops) < 2:
            # Add default stops if missing
            if len(stops) == 0:
                stops = [
                    GradientStop(0.0, 'black', 1.0),
                    GradientStop(1.0, 'white', 1.0)
                ]
            elif len(stops) == 1:
                # Duplicate the single stop
                single_stop = stops[0]
                if single_stop.offset == 0.0:
                    stops.append(GradientStop(1.0, single_stop.color, single_stop.opacity))
                else:
                    stops.insert(0, GradientStop(0.0, single_stop.color, single_stop.opacity))
        
        return stops
    
    def _parse_coordinate(self, coord_str: str) -> float:
        """Parse coordinate string to float value."""
        if not coord_str:
            return 0.0
        
        coord_str = coord_str.strip()
        
        # Handle percentage values
        if coord_str.endswith('%'):
            return float(coord_str[:-1]) / 100.0
        
        # Handle unit values (px, em, etc.) - for now just strip units
        coord_str = re.sub(r'[a-zA-Z%]+$', '', coord_str)
        
        try:
            return float(coord_str)
        except ValueError:
            return 0.0
    
    def _parse_style_string(self, style: str) -> Dict[str, str]:
        """Parse CSS style string into property dictionary."""
        properties = {}
        
        for prop in style.split(';'):
            prop = prop.strip()
            if ':' in prop:
                key, value = prop.split(':', 1)
                properties[key.strip()] = value.strip()
        
        return properties
    
    def _generate_css_linear_gradient(self, x1: float, y1: float, x2: float, y2: float, 
                                    stops: List[GradientStop]) -> str:
        """Generate CSS linear gradient equivalent."""
        # Convert coordinates to angle (in degrees)
        dx = x2 - x1
        dy = y2 - y1
        
        if dx == 0 and dy == 0:
            angle = 0
        else:
            angle = math.degrees(math.atan2(dy, dx))
            # Convert to CSS angle (0deg = up, clockwise)
            angle = 90 - angle
        
        # Format angle as integer if it's a whole number
        formatted_angle = int(angle) if angle == int(angle) else angle
        
        # Generate stop strings
        stop_strings = []
        for stop in stops:
            offset_percent = int(stop.offset * 100) if stop.offset * 100 == int(stop.offset * 100) else stop.offset * 100
            if stop.opacity == 1.0:
                stop_strings.append(f"{stop.color} {offset_percent}%")
            else:
                # Handle opacity by converting to rgba if needed
                if stop.color.startswith('#'):
                    r, g, b = stop._parse_color_to_rgb(stop.color)
                    stop_strings.append(f"rgba({int(r*255)}, {int(g*255)}, {int(b*255)}, {stop.opacity}) {offset_percent}%")
                else:
                    stop_strings.append(f"{stop.color} {offset_percent}%")
        
        return f"linear-gradient({formatted_angle}deg, {', '.join(stop_strings)})"
    
    def _generate_css_radial_gradient(self, cx: float, cy: float, r: float, 
                                    stops: List[GradientStop]) -> str:
        """Generate CSS radial gradient equivalent."""
        # Format center position
        cx_percent = int(cx * 100) if cx * 100 == int(cx * 100) else cx * 100
        cy_percent = int(cy * 100) if cy * 100 == int(cy * 100) else cy * 100
        
        # Generate stop strings
        stop_strings = []
        for stop in stops:
            offset_percent = int(stop.offset * 100) if stop.offset * 100 == int(stop.offset * 100) else stop.offset * 100
            if stop.opacity == 1.0:
                stop_strings.append(f"{stop.color} {offset_percent}%")
            else:
                # Handle opacity by converting to rgba if needed
                if stop.color.startswith('#'):
                    r_val, g_val, b_val = stop._parse_color_to_rgb(stop.color)
                    stop_strings.append(f"rgba({int(r_val*255)}, {int(g_val*255)}, {int(b_val*255)}, {stop.opacity}) {offset_percent}%")
                else:
                    stop_strings.append(f"{stop.color} {offset_percent}%")
        
        return f"radial-gradient(circle at {cx_percent}% {cy_percent}%, {', '.join(stop_strings)})"
    
    def get_processed_gradient(self, gradient_id: str) -> Optional[GradientResult]:
        """Get a previously processed gradient by ID."""
        return self.processed_gradients.get(gradient_id)
    
    def get_processed_pattern(self, pattern_id: str) -> Optional[PatternResult]:
        """Get a previously processed pattern by ID."""
        return self.processed_patterns.get(pattern_id)
    
    def get_supported_gradients(self) -> List[str]:
        """Get list of supported gradient types."""
        return list(self.SUPPORTED_GRADIENTS)
    
    def get_supported_patterns(self) -> List[str]:
        """Get list of supported pattern types."""
        return list(self.SUPPORTED_PATTERNS)
    
    def clear_cache(self) -> None:
        """Clear all cached gradient and pattern results."""
        self.gradient_cache.clear()
        self.pattern_cache.clear()
        self.processed_gradients.clear()
        self.processed_patterns.clear()