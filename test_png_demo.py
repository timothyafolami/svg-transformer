#!/usr/bin/env python3
"""Demo script to test PNG engine functionality."""

from svg_transformer.engines.png import PNGEngine
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.options import PNGOptions
from pathlib import Path

def main():
    print("🧪 PNG Engine Demo")
    
    # Create components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)
    png_engine = PNGEngine(config_manager)
    
    # Create a test SVG
    svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
    <svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
        <defs>
            <linearGradient id="grad1" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#ff6b6b"/>
                <stop offset="100%" stop-color="#4ecdc4"/>
            </linearGradient>
        </defs>
        <rect x="20" y="20" width="160" height="160" fill="url(#grad1)" rx="20"/>
        <circle cx="100" cy="100" r="40" fill="white" opacity="0.8"/>
        <text x="100" y="110" text-anchor="middle" font-family="Arial" font-size="16" fill="#333">
            SVG → PNG
        </text>
    </svg>'''
    
    print("📄 Parsing SVG...")
    doc = parser.parse(svg_content)
    features = detector.analyze_features(doc)
    
    print(f"✅ SVG parsed successfully")
    print(f"   - Elements: {features.element_count}")
    print(f"   - Complexity: {features.complexity_score:.2f}")
    
    # Test different PNG options
    test_cases = [
        ("Basic PNG (300 DPI)", PNGOptions(dpi=300)),
        ("High Resolution", PNGOptions(resolution=(400, 400))),
        ("With Background", PNGOptions(dpi=150, background_color="#f0f0f0")),
        ("Optimized", PNGOptions(dpi=200, optimize=True, compression_level=9)),
    ]
    
    for name, options in test_cases:
        print(f"\n🔄 Testing: {name}")
        try:
            result = png_engine.render(doc, options)
            print(f"✅ Success! Generated {len(result):,} bytes")
            
            # Verify PNG signature
            if result.startswith(b'\x89PNG\r\n\x1a\n'):
                print("✅ Valid PNG signature")
            else:
                print("❌ Invalid PNG signature")
                
        except Exception as e:
            print(f"❌ Failed: {e}")
    
    # Show engine statistics
    stats = png_engine.get_performance_metrics()
    print(f"\n📊 Engine Statistics:")
    print(f"   - Conversions: {stats['conversions_performed']}")
    print(f"   - Success rate: {stats['success_rate']:.1%}")
    print(f"   - Avg time: {stats['average_processing_time']:.3f}s")
    
    # Show feature support
    report = png_engine.get_feature_support_report(doc)
    print(f"\n📋 Feature Support:")
    print(f"   - Support: {report['support_percentage']:.1f}%")
    print(f"   - Supported: {len(report['supported_features'])} features")
    print(f"   - Unsupported: {len(report['unsupported_features'])} features")
    
    print(f"\n✅ PNG Engine demo completed successfully!")

if __name__ == "__main__":
    main()