#!/usr/bin/env python3
"""Comprehensive test for gradient and pattern handler with real SVG content."""

from xml.etree.ElementTree import fromstring, Element
from svg_transformer.handlers.gradient_pattern_handler import GradientPatternHandler


def test_real_svg_gradients():
    """Test gradient handler with real SVG gradient definitions."""
    
    # Real SVG content with various gradient types
    svg_content = """
    <svg xmlns="http://www.w3.org/2000/svg" width="400" height="300" viewBox="0 0 400 300">
        <defs>
            <!-- Linear gradient - horizontal -->
            <linearGradient id="horizontal" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stop-color="#ff0000"/>
                <stop offset="50%" stop-color="#00ff00"/>
                <stop offset="100%" stop-color="#0000ff"/>
            </linearGradient>
            
            <!-- Linear gradient - vertical with opacity -->
            <linearGradient id="vertical" x1="0%" y1="0%" x2="0%" y2="100%">
                <stop offset="0%" stop-color="#ffffff" stop-opacity="1"/>
                <stop offset="100%" stop-color="#000000" stop-opacity="0.5"/>
            </linearGradient>
            
            <!-- Linear gradient - diagonal with transform -->
            <linearGradient id="diagonal" x1="0%" y1="0%" x2="100%" y2="100%" 
                           gradientTransform="rotate(30)">
                <stop offset="0%" stop-color="#ff6b6b"/>
                <stop offset="25%" stop-color="#4ecdc4"/>
                <stop offset="75%" stop-color="#45b7d1"/>
                <stop offset="100%" stop-color="#96ceb4"/>
            </linearGradient>
            
            <!-- Radial gradient - centered -->
            <radialGradient id="centered" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#ffd93d"/>
                <stop offset="100%" stop-color="#ff6b35"/>
            </radialGradient>
            
            <!-- Radial gradient - off-center with focal point -->
            <radialGradient id="focal" cx="60%" cy="40%" r="80%" fx="30%" fy="20%">
                <stop offset="0%" stop-color="#ffffff"/>
                <stop offset="30%" stop-color="#87ceeb"/>
                <stop offset="70%" stop-color="#4682b4"/>
                <stop offset="100%" stop-color="#191970"/>
            </radialGradient>
            
            <!-- Pattern - simple checkerboard -->
            <pattern id="checkerboard" x="0" y="0" width="20" height="20" 
                    patternUnits="userSpaceOnUse">
                <rect x="0" y="0" width="10" height="10" fill="#333"/>
                <rect x="10" y="10" width="10" height="10" fill="#333"/>
            </pattern>
            
            <!-- Pattern - complex with transforms -->
            <pattern id="complex_pattern" x="0" y="0" width="40" height="40" 
                    patternUnits="userSpaceOnUse" patternTransform="rotate(45) scale(0.8)">
                <circle cx="20" cy="20" r="8" fill="#ff6b6b"/>
                <rect x="15" y="15" width="10" height="10" fill="#4ecdc4" opacity="0.7"/>
                <line x1="0" y1="20" x2="40" y2="20" stroke="#45b7d1" stroke-width="2"/>
            </pattern>
            
            <!-- Gradient with style attributes -->
            <linearGradient id="styled">
                <stop offset="0%" style="stop-color:#ff0080;stop-opacity:0.8"/>
                <stop offset="50%" style="stop-color:rgb(0,255,128);stop-opacity:1.0"/>
                <stop offset="100%" style="stop-color:hsl(240,100%,50%);stop-opacity:0.6"/>
            </linearGradient>
        </defs>
        
        <!-- Usage examples -->
        <rect x="10" y="10" width="100" height="50" fill="url(#horizontal)"/>
        <rect x="120" y="10" width="50" height="100" fill="url(#vertical)"/>
        <rect x="180" y="10" width="80" height="80" fill="url(#diagonal)"/>
        <circle cx="320" cy="50" r="40" fill="url(#centered)"/>
        <ellipse cx="320" cy="150" rx="50" ry="30" fill="url(#focal)"/>
        <rect x="10" y="120" width="100" height="100" fill="url(#checkerboard)"/>
        <rect x="120" y="120" width="100" height="100" fill="url(#complex_pattern)"/>
        <polygon points="10,240 60,240 35,280" fill="url(#styled)"/>
    </svg>
    """
    
    print("🎨 Comprehensive Gradient and Pattern Test")
    print("=" * 50)
    
    # Parse SVG
    root = fromstring(svg_content)
    
    # Find defs section
    defs = root.find('.//{http://www.w3.org/2000/svg}defs')
    if defs is None:
        defs = root.find('.//defs')
    
    if defs is None:
        print("❌ No defs section found")
        return
    
    # Initialize handler
    handler = GradientPatternHandler()
    context = {'dpi': 300, 'scale_factor': 1.0}
    
    # Process all gradients and patterns
    results = {}
    
    for child in defs:
        tag_name = child.tag.split('}')[-1] if '}' in child.tag else child.tag
        element_id = child.get('id', 'unnamed')
        
        if handler.can_handle(child):
            print(f"\n🔍 Processing {tag_name}: {element_id}")
            result = handler.process(child, context)
            results[element_id] = result
            
            if result.success:
                if hasattr(result, 'gradient_type'):
                    print(f"   ✅ Gradient: {result.gradient_type}")
                    print(f"   - Stops: {result.stops_count}")
                    if 'css_equivalent' in result.processed_data:
                        css = result.processed_data['css_equivalent']
                        print(f"   - CSS: {css[:80]}{'...' if len(css) > 80 else ''}")
                else:
                    print(f"   ✅ Pattern: {result.pattern_type}")
                    print(f"   - Has transforms: {result.has_transforms}")
                    print(f"   - Content elements: {len(result.processed_data['content'])}")
            else:
                print(f"   ❌ Failed: {result.error_message}")
    
    # Summary
    successful = sum(1 for r in results.values() if r.success)
    total = len(results)
    
    print(f"\n📊 PROCESSING SUMMARY:")
    print(f"   - Total elements: {total}")
    print(f"   - Successful: {successful}")
    print(f"   - Failed: {total - successful}")
    print(f"   - Success rate: {successful/total*100:.1f}%")
    
    # Detailed analysis
    gradients = [r for r in results.values() if hasattr(r, 'gradient_type') and r.success]
    patterns = [r for r in results.values() if hasattr(r, 'pattern_type') and r.success]
    
    print(f"\n🌈 GRADIENT ANALYSIS:")
    print(f"   - Linear gradients: {sum(1 for g in gradients if g.gradient_type == 'linear')}")
    print(f"   - Radial gradients: {sum(1 for g in gradients if g.gradient_type == 'radial')}")
    print(f"   - Average stops per gradient: {sum(g.stops_count for g in gradients) / len(gradients):.1f}")
    
    print(f"\n🎨 PATTERN ANALYSIS:")
    print(f"   - Total patterns: {len(patterns)}")
    print(f"   - Patterns with transforms: {sum(1 for p in patterns if p.has_transforms)}")
    print(f"   - Average content elements: {sum(len(p.processed_data['content']) for p in patterns) / len(patterns):.1f}")
    
    # Test specific features
    print(f"\n🔬 FEATURE TESTS:")
    
    # Test gradient with transforms
    diagonal_result = results.get('diagonal')
    if diagonal_result and diagonal_result.success:
        transform = diagonal_result.processed_data.get('transform', '')
        print(f"   ✅ Gradient transforms: {transform}")
    
    # Test pattern with complex content
    complex_result = results.get('complex_pattern')
    if complex_result and complex_result.success:
        content_types = [c['tag'] for c in complex_result.processed_data['content']]
        print(f"   ✅ Complex pattern content: {', '.join(content_types)}")
    
    # Test style attribute parsing
    styled_result = results.get('styled')
    if styled_result and styled_result.success:
        stops = styled_result.processed_data['stops']
        has_style_stops = any(stop.opacity != 1.0 for stop in stops)
        print(f"   ✅ Style attribute parsing: {has_style_stops}")
    
    # Test caching
    print(f"\n💾 CACHE PERFORMANCE:")
    print(f"   - Gradient cache entries: {len(handler.gradient_cache)}")
    print(f"   - Pattern cache entries: {len(handler.pattern_cache)}")
    
    # Test cache retrieval
    cached_horizontal = handler.get_processed_gradient('horizontal')
    cached_checkerboard = handler.get_processed_pattern('checkerboard')
    
    print(f"   - Gradient retrieval: {'✅' if cached_horizontal else '❌'}")
    print(f"   - Pattern retrieval: {'✅' if cached_checkerboard else '❌'}")
    
    print(f"\n✨ Comprehensive test completed!")
    return results


def test_edge_cases():
    """Test edge cases and error handling."""
    print(f"\n🧪 EDGE CASE TESTING:")
    print("-" * 30)
    
    handler = GradientPatternHandler()
    context = {'dpi': 300, 'scale_factor': 1.0}
    
    # Test gradient with no stops
    empty_grad = Element('linearGradient')
    empty_grad.set('id', 'empty')
    result = handler.process(empty_grad, context)
    print(f"   Empty gradient: {'✅' if result.success and result.stops_count == 2 else '❌'}")
    
    # Test gradient with single stop
    single_grad = Element('linearGradient')
    single_grad.set('id', 'single')
    stop = Element('stop')
    stop.set('offset', '50%')
    stop.set('stop-color', 'red')
    single_grad.append(stop)
    result = handler.process(single_grad, context)
    print(f"   Single stop gradient: {'✅' if result.success and result.stops_count == 2 else '❌'}")
    
    # Test invalid coordinates
    invalid_grad = Element('linearGradient')
    invalid_grad.set('x1', 'invalid')
    invalid_grad.set('y1', 'also-invalid')
    stop = Element('stop')
    stop.set('offset', '0%')
    stop.set('stop-color', 'blue')
    invalid_grad.append(stop)
    result = handler.process(invalid_grad, context)
    print(f"   Invalid coordinates: {'✅' if result.success else '❌'}")
    
    # Test unsupported element
    unsupported = Element('unsupportedGradient')
    result = handler.process(unsupported, context)
    print(f"   Unsupported element: {'✅' if not result.success else '❌'}")
    
    print(f"   Edge case testing completed!")


if __name__ == "__main__":
    results = test_real_svg_gradients()
    test_edge_cases()