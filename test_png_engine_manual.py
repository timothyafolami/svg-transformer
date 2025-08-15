#!/usr/bin/env python3
"""Manual test of PNG engine functionality."""

from svg_transformer.engines.png import PNGEngine
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.options import PNGOptions
from pathlib import Path

def test_png_engine():
    """Test PNG engine with a real SVG."""
    print("🧪 Testing PNG Engine")
    
    # Create components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)
    engine = PNGEngine(config_manager)
    
    print(f"✅ PNG Engine created: {engine.__class__.__name__}")
    print(f"✅ Supported formats: {engine.get_supported_formats()}")
    
    # Create a test SVG
    svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
    <svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
        <defs>
            <linearGradient id="grad1" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="red"/>
                <stop offset="100%" stop-color="blue"/>
            </linearGradient>
        </defs>
        <rect x="20" y="20" width="160" height="160" fill="url(#grad1)" stroke="black" stroke-width="3"/>
        <circle cx="100" cy="100" r="40" fill="yellow" opacity="0.7"/>
        <text x="100" y="180" text-anchor="middle" font-family="Arial" font-size="16" fill="white">PNG Test</text>
    </svg>'''
    
    print(f"\\n📄 Created test SVG")
    
    try:
        # Parse and analyze
        doc = parser.parse(svg_content)
        features = detector.analyze_features(doc)
        
        print(f"✅ SVG parsed and analyzed")
        print(f"   - Elements: {features.element_count}")
        print(f"   - Complexity: {features.complexity_score:.2f}")
        print(f"   - Features: {features.get_all_features()}")
        
        # Test different PNG options
        test_cases = [
            ("Basic PNG", PNGOptions(dpi=150)),
            ("High DPI PNG", PNGOptions(dpi=300, scale_factor=1.0)),
            ("Custom Resolution", PNGOptions(resolution=(400, 400))),
            ("With Background", PNGOptions(dpi=150, background_color="#f0f0f0")),
            ("Optimized PNG", PNGOptions(dpi=150, optimize=True, compression_level=9))
        ]
        
        for test_name, options in test_cases:
            print(f"\\n🔄 Testing: {test_name}")
            
            try:
                result = engine.render(doc, options)
                
                print(f"   ✅ Rendered successfully")
                print(f"   - Output size: {len(result):,} bytes")
                print(f"   - PNG signature: {result[:8].hex()}")
                
                # Verify it's a valid PNG
                if result.startswith(b'\\x89PNG\\r\\n\\x1a\\n'):
                    print(f"   ✅ Valid PNG signature")
                else:
                    print(f"   ❌ Invalid PNG signature")
                
            except Exception as e:
                print(f"   ❌ Failed: {e}")
        
        # Test engine statistics
        print(f"\\n📊 Engine Statistics:")
        stats = engine.get_performance_metrics()
        for key, value in stats.items():
            print(f"   - {key}: {value}")
        
        # Test feature support report
        print(f"\\n📋 Feature Support Report:")
        report = engine.get_feature_support_report(doc)
        print(f"   - Total features: {report['total_features']}")
        print(f"   - Support percentage: {report['support_percentage']:.1f}%")
        print(f"   - Supported: {report['supported_features']}")
        print(f"   - Unsupported: {report['unsupported_features']}")
        print(f"   - Warnings: {report['warnings']}")
        
        # Test engine info
        print(f"\\n🔧 Engine Information:")
        info = engine.get_engine_info()
        for key, value in info.items():
            if key not in ['supported_features', 'statistics', 'configuration']:
                print(f"   - {key}: {value}")
        
        print(f"\\n✅ All PNG engine tests completed successfully!")
        
    except Exception as e:
        print(f"❌ PNG engine test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_png_engine()