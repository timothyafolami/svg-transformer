"""Test script for filter effects functionality."""

import time
from pathlib import Path
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.engines.png import PNGEngine
from svg_transformer.models.options import PNGOptions
from svg_transformer.handlers.filter_handler import FilterHandler


def create_filter_heavy_svg():
    """Create an SVG with various filter effects for testing."""
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" 
     width="400" height="300" viewBox="0 0 400 300">
  
  <defs>
    <!-- Gaussian Blur Filter -->
    <filter id="blur-filter" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
    </filter>
    
    <!-- Drop Shadow Filter -->
    <filter id="drop-shadow" x="-50%" y="-50%" width="200%" height="200%">
      <feDropShadow dx="3" dy="3" stdDeviation="2" flood-color="black" flood-opacity="0.5"/>
    </filter>
    
    <!-- Complex Multi-Stage Filter -->
    <filter id="complex-filter" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="4" result="blur"/>
      <feOffset in="blur" dx="5" dy="5" result="offset"/>
      <feFlood flood-color="#ff0000" flood-opacity="0.3" result="flood"/>
      <feComposite in="flood" in2="offset" operator="in" result="shadow"/>
      <feComposite in="shadow" in2="SourceGraphic" operator="over"/>
    </filter>
    
    <!-- Color Matrix Filter -->
    <filter id="color-matrix">
      <feColorMatrix type="saturate" values="0.3"/>
    </filter>
    
    <!-- Morphology Filter -->
    <filter id="morphology">
      <feMorphology operator="dilate" radius="2"/>
    </filter>
    
    <!-- Lighting Filter -->
    <filter id="lighting" x="-50%" y="-50%" width="200%" height="200%">
      <feDiffuseLighting surfaceScale="1" diffuseConstant="1" lighting-color="white">
        <feDistantLight azimuth="45" elevation="60"/>
      </feDiffuseLighting>
    </filter>
    
    <!-- Turbulence and Displacement -->
    <filter id="turbulence" x="-50%" y="-50%" width="200%" height="200%">
      <feTurbulence baseFrequency="0.1" numOctaves="2" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="10"/>
    </filter>
  </defs>
  
  <!-- Test shapes with different filters -->
  <rect x="20" y="20" width="80" height="60" fill="blue" filter="url(#blur-filter)"/>
  <circle cx="150" cy="50" r="30" fill="red" filter="url(#drop-shadow)"/>
  <rect x="220" y="20" width="80" height="60" fill="green" filter="url(#complex-filter)"/>
  <ellipse cx="350" cy="50" rx="40" ry="25" fill="purple" filter="url(#color-matrix)"/>
  
  <rect x="20" y="120" width="80" height="60" fill="orange" filter="url(#morphology)"/>
  <polygon points="150,120 180,160 120,160" fill="yellow" filter="url(#lighting)"/>
  <rect x="220" y="120" width="80" height="60" fill="cyan" filter="url(#turbulence)"/>
  
  <!-- Text with filters -->
  <text x="50" y="220" font-family="Arial" font-size="16" fill="black" filter="url(#blur-filter)">Blurred Text</text>
  <text x="200" y="220" font-family="Arial" font-size="16" fill="darkblue" filter="url(#drop-shadow)">Shadow Text</text>
  
  <!-- Combined filters -->
  <rect x="50" y="240" width="300" height="40" fill="lightgray" 
        filter="url(#blur-filter) url(#color-matrix)" opacity="0.8"/>
</svg>'''


def test_filter_handler_standalone():
    """Test the FilterHandler independently."""
    print("🧪 Testing FilterHandler standalone...")
    
    filter_handler = FilterHandler()
    
    # Test basic filter support
    supported_filters = filter_handler.get_supported_filters()
    print(f"   ✅ Supports {len(supported_filters)} filter types")
    
    fallback_filters = filter_handler.get_fallback_filters()
    print(f"   ✅ Has fallbacks for {len(fallback_filters)} filter types")
    
    # Test individual filter processing
    from xml.etree.ElementTree import Element
    
    # Test Gaussian blur
    blur_elem = Element('feGaussianBlur')
    blur_elem.set('stdDeviation', '3')
    
    context = {'dpi': 300, 'scale_factor': 1.0}
    result = filter_handler.process(blur_elem, context)
    
    if result.success:
        print(f"   ✅ Gaussian blur processed: {result.processed_data.get('css_equivalent', 'N/A')}")
    else:
        print(f"   ❌ Gaussian blur failed: {result.error_message}")
    
    # Test drop shadow
    shadow_elem = Element('feDropShadow')
    shadow_elem.set('dx', '2')
    shadow_elem.set('dy', '2')
    shadow_elem.set('stdDeviation', '1')
    shadow_elem.set('flood-color', 'black')
    
    result = filter_handler.process(shadow_elem, context)
    
    if result.success:
        print(f"   ✅ Drop shadow processed: {result.processed_data.get('css_equivalent', 'N/A')}")
    else:
        print(f"   ❌ Drop shadow failed: {result.error_message}")


def test_png_engine_with_filters():
    """Test PNG engine with filter-heavy SVG."""
    print("\n🎨 Testing PNG engine with filter effects...")
    
    # Create components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)
    png_engine = PNGEngine(config_manager)
    
    # Create filter-heavy SVG
    svg_content = create_filter_heavy_svg()
    
    # Parse and analyze
    print("   📄 Parsing filter-heavy SVG...")
    doc = parser.parse(svg_content)
    features = detector.analyze_features(doc)
    
    print(f"   📊 Detected features:")
    print(f"      - Filters: {features.filters}")
    print(f"      - Basic shapes: {features.basic_shapes}")
    print(f"      - Text elements: {features.text_elements}")
    print(f"      - Complexity score: {features.complexity_score:.2f}")
    
    # Test PNG conversion with different options
    test_cases = [
        ("Standard PNG", PNGOptions(resolution=(400, 300), dpi=150)),
        ("High DPI PNG", PNGOptions(resolution=(800, 600), dpi=300)),
        ("Scaled PNG", PNGOptions(dpi=150, scale_factor=1.5)),
        ("Optimized PNG", PNGOptions(resolution=(400, 300), optimize=True, compression_level=9))
    ]
    
    output_dir = Path("test_output_filters")
    output_dir.mkdir(exist_ok=True)
    
    for test_name, options in test_cases:
        print(f"\n   🖼️  Testing {test_name}...")
        
        try:
            start_time = time.time()
            result = png_engine.render(doc, options)
            processing_time = time.time() - start_time
            
            # Save result
            output_path = output_dir / f"filter_test_{test_name.lower().replace(' ', '_')}.png"
            with open(output_path, 'wb') as f:
                f.write(result)
            
            print(f"      ✅ Generated {test_name}: {len(result)} bytes in {processing_time:.2f}s")
            print(f"         Saved to: {output_path}")
            
        except Exception as e:
            print(f"      ❌ Failed {test_name}: {e}")
    
    # Test engine statistics
    stats = png_engine.get_performance_metrics()
    print(f"\n   📈 Engine Performance:")
    print(f"      - Conversions: {stats['conversions_performed']}")
    print(f"      - Success rate: {stats['success_rate']:.1%}")
    print(f"      - Average time: {stats['average_processing_time']:.2f}s")
    
    # Test filter-specific statistics
    if hasattr(png_engine, 'conversion_stats'):
        filter_stats = png_engine.conversion_stats
        if 'filters_processed' in filter_stats:
            print(f"      - Filters processed: {filter_stats['filters_processed']}")
            print(f"      - Filters enhanced: {filter_stats.get('filters_enhanced', 0)}")


def test_filter_fallbacks():
    """Test filter fallback mechanisms."""
    print("\n🔄 Testing filter fallback mechanisms...")
    
    filter_handler = FilterHandler()
    
    # Test fallback for supported filter
    from xml.etree.ElementTree import Element
    
    blur_elem = Element('feGaussianBlur')
    blur_elem.set('stdDeviation', '2')
    
    context = {'dpi': 300, 'scale_factor': 1.0}
    
    # Test normal processing
    result = filter_handler.process(blur_elem, context)
    print(f"   ✅ Normal processing: {result.success}")
    
    # Test fallback mechanism directly
    fallback_result = filter_handler._apply_filter_fallback(blur_elem, context)
    print(f"   ✅ Fallback processing: {fallback_result.success}")
    print(f"      Fallback used: {fallback_result.fallback_used}")
    print(f"      Fallback value: {fallback_result.processed_data.get('value', 'N/A')}")
    
    # Test unsupported filter
    unsupported_elem = Element('feUnsupportedFilter')
    unsupported_result = filter_handler.process(unsupported_elem, context)
    print(f"   ❌ Unsupported filter: {unsupported_result.success}")
    print(f"      Error: {unsupported_result.error_message}")


def main():
    """Run all filter effect tests."""
    print("🚀 Starting Filter Effects Test Suite")
    print("=" * 50)
    
    try:
        # Test 1: FilterHandler standalone
        test_filter_handler_standalone()
        
        # Test 2: PNG engine with filters
        test_png_engine_with_filters()
        
        # Test 3: Fallback mechanisms
        test_filter_fallbacks()
        
        print("\n" + "=" * 50)
        print("✅ All filter effect tests completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()