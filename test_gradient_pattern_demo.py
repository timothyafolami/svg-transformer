#!/usr/bin/env python3
"""Demo script for gradient and pattern handler functionality."""

from xml.etree.ElementTree import Element, SubElement, tostring
from svg_transformer.handlers.gradient_pattern_handler import GradientPatternHandler


def create_sample_linear_gradient():
    """Create a sample linear gradient element."""
    gradient = Element('linearGradient')
    gradient.set('id', 'sample_linear')
    gradient.set('x1', '0%')
    gradient.set('y1', '0%')
    gradient.set('x2', '100%')
    gradient.set('y2', '100%')  # Diagonal gradient
    gradient.set('gradientUnits', 'objectBoundingBox')
    
    # Add gradient stops
    stop1 = SubElement(gradient, 'stop')
    stop1.set('offset', '0%')
    stop1.set('stop-color', '#ff6b6b')
    stop1.set('stop-opacity', '1.0')
    
    stop2 = SubElement(gradient, 'stop')
    stop2.set('offset', '50%')
    stop2.set('stop-color', '#4ecdc4')
    stop2.set('stop-opacity', '0.8')
    
    stop3 = SubElement(gradient, 'stop')
    stop3.set('offset', '100%')
    stop3.set('stop-color', '#45b7d1')
    stop3.set('stop-opacity', '1.0')
    
    return gradient


def create_sample_radial_gradient():
    """Create a sample radial gradient element."""
    gradient = Element('radialGradient')
    gradient.set('id', 'sample_radial')
    gradient.set('cx', '50%')
    gradient.set('cy', '30%')
    gradient.set('r', '70%')
    gradient.set('fx', '40%')
    gradient.set('fy', '20%')
    gradient.set('gradientUnits', 'objectBoundingBox')
    
    # Add gradient stops
    stop1 = SubElement(gradient, 'stop')
    stop1.set('offset', '0%')
    stop1.set('stop-color', '#ffffff')
    
    stop2 = SubElement(gradient, 'stop')
    stop2.set('offset', '70%')
    stop2.set('stop-color', '#ffd93d')
    
    stop3 = SubElement(gradient, 'stop')
    stop3.set('offset', '100%')
    stop3.set('stop-color', '#ff6b35')
    
    return gradient


def create_sample_pattern():
    """Create a sample pattern element."""
    pattern = Element('pattern')
    pattern.set('id', 'sample_pattern')
    pattern.set('x', '0')
    pattern.set('y', '0')
    pattern.set('width', '20')
    pattern.set('height', '20')
    pattern.set('patternUnits', 'userSpaceOnUse')
    pattern.set('patternTransform', 'rotate(45)')
    
    # Add pattern content - a simple checkerboard
    rect1 = SubElement(pattern, 'rect')
    rect1.set('x', '0')
    rect1.set('y', '0')
    rect1.set('width', '10')
    rect1.set('height', '10')
    rect1.set('fill', '#333333')
    
    rect2 = SubElement(pattern, 'rect')
    rect2.set('x', '10')
    rect2.set('y', '10')
    rect2.set('width', '10')
    rect2.set('height', '10')
    rect2.set('fill', '#333333')
    
    return pattern


def demo_gradient_pattern_handler():
    """Demonstrate gradient and pattern handler functionality."""
    print("🎨 SVG Gradient and Pattern Handler Demo")
    print("=" * 50)
    
    # Initialize handler
    handler = GradientPatternHandler()
    context = {'dpi': 300, 'scale_factor': 1.0}
    
    print(f"\n📋 Handler Info:")
    print(f"   - Supported gradients: {handler.get_supported_gradients()}")
    print(f"   - Supported patterns: {handler.get_supported_patterns()}")
    
    # Test linear gradient
    print(f"\n🌈 LINEAR GRADIENT TEST:")
    linear_grad = create_sample_linear_gradient()
    print(f"   - Processing: {linear_grad.get('id')}")
    
    result = handler.process(linear_grad, context)
    if result.success:
        print(f"   ✅ Success! Type: {result.gradient_type}")
        print(f"   - Stops: {result.stops_count}")
        print(f"   - Coordinates: {result.processed_data['coordinates']}")
        print(f"   - CSS: {result.processed_data['css_equivalent']}")
    else:
        print(f"   ❌ Failed: {result.error_message}")
    
    # Test radial gradient
    print(f"\n🔵 RADIAL GRADIENT TEST:")
    radial_grad = create_sample_radial_gradient()
    print(f"   - Processing: {radial_grad.get('id')}")
    
    result = handler.process(radial_grad, context)
    if result.success:
        print(f"   ✅ Success! Type: {result.gradient_type}")
        print(f"   - Stops: {result.stops_count}")
        print(f"   - Center: ({result.processed_data['coordinates']['cx']}, {result.processed_data['coordinates']['cy']})")
        print(f"   - Radius: {result.processed_data['coordinates']['r']}")
        print(f"   - CSS: {result.processed_data['css_equivalent']}")
    else:
        print(f"   ❌ Failed: {result.error_message}")
    
    # Test pattern
    print(f"\n🎨 PATTERN TEST:")
    pattern = create_sample_pattern()
    print(f"   - Processing: {pattern.get('id')}")
    
    result = handler.process(pattern, context)
    if result.success:
        print(f"   ✅ Success! Type: {result.pattern_type}")
        print(f"   - Has transforms: {result.has_transforms}")
        print(f"   - Dimensions: {result.processed_data['dimensions']}")
        print(f"   - Content elements: {len(result.processed_data['content'])}")
        print(f"   - Transform: {result.processed_data['transform']}")
    else:
        print(f"   ❌ Failed: {result.error_message}")
    
    # Test caching
    print(f"\n💾 CACHING TEST:")
    print(f"   - Re-processing linear gradient...")
    result2 = handler.process(linear_grad, context)
    cached_result = handler.get_processed_gradient('sample_linear')
    
    if cached_result:
        print(f"   ✅ Gradient cached successfully!")
        print(f"   - Cached type: {cached_result.gradient_type}")
    else:
        print(f"   ❌ Caching failed")
    
    # Test complex gradient with style attributes
    print(f"\n🎭 COMPLEX GRADIENT TEST:")
    complex_grad = Element('linearGradient')
    complex_grad.set('id', 'complex_grad')
    
    # Stop with style attribute
    stop = SubElement(complex_grad, 'stop')
    stop.set('offset', '0%')
    stop.set('style', 'stop-color:rgb(255,100,50);stop-opacity:0.7')
    
    stop2 = SubElement(complex_grad, 'stop')
    stop2.set('offset', '100%')
    stop2.set('stop-color', '#00ff00')
    
    result = handler.process(complex_grad, context)
    if result.success:
        print(f"   ✅ Complex gradient processed!")
        print(f"   - CSS: {result.processed_data['css_equivalent']}")
    else:
        print(f"   ❌ Failed: {result.error_message}")
    
    # Performance summary
    print(f"\n📊 SUMMARY:")
    print(f"   - Total gradients processed: {len(handler.processed_gradients)}")
    print(f"   - Total patterns processed: {len(handler.processed_patterns)}")
    print(f"   - Cache entries: {len(handler.gradient_cache) + len(handler.pattern_cache)}")
    
    print(f"\n✨ Demo completed successfully!")


if __name__ == "__main__":
    demo_gradient_pattern_handler()