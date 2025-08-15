#!/usr/bin/env python3
"""Test feature analysis with real SVG files."""

from pathlib import Path
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.utils.config import DefaultConfigManager


def test_feature_analysis():
    """Test feature analysis on a real SVG file."""
    # Initialize components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)

    # Test with the real SVG file
    svg_file = Path("tests/edited_1.svg")

    if not svg_file.exists():
        print(f"SVG file not found: {svg_file}")
        return

    print(f"Analyzing features in: {svg_file}")
    print(f"File size: {svg_file.stat().st_size:,} bytes")

    try:
        # Parse the SVG
        doc = parser.parse(svg_file)
        print("✅ Parsing successful!")

        # Analyze features
        features = detector.analyze_features(doc)
        print("✅ Feature analysis completed!")

        # Display comprehensive feature analysis
        print(f"\n📊 FEATURE ANALYSIS REPORT")
        print(f"=" * 50)

        print(f"\n🏗️  STRUCTURE:")
        print(f"   - Element count: {features.element_count:,}")
        print(f"   - Max nesting depth: {features.max_nesting_depth}")
        print(f"   - Has viewBox: {features.has_viewbox}")
        print(f"   - Complexity score: {features.complexity_score:.3f}")

        print(f"\n🎨 VISUAL ELEMENTS:")
        print(f"   - Basic shapes: {features.basic_shapes}")
        print(f"   - Text elements: {features.text_elements}")
        print(f"   - Transformations: {features.transformations}")

        print(f"\n🌈 ADVANCED GRAPHICS:")
        print(f"   - Gradients: {len(features.gradients)} types")
        if features.gradients:
            for grad in features.gradients:
                print(f"     • {grad}")

        print(f"   - Patterns: {len(features.patterns)} types")
        if features.patterns:
            for pattern in features.patterns:
                print(f"     • {pattern}")

        print(f"   - Filters: {len(features.filters)} types")
        if features.filters:
            for filter_type in features.filters:
                print(f"     • {filter_type}")

        print(f"\n🎬 DYNAMIC FEATURES:")
        print(f"   - Animations: {len(features.animations)} types")
        if features.animations:
            for anim in features.animations:
                print(f"     • {anim}")
        print(f"   - Scripts: {features.scripts}")

        print(f"\n🔗 ADVANCED FEATURES:")
        print(f"   - Masks: {features.masks}")
        print(f"   - Clipping paths: {features.clipping_paths}")
        print(f"   - Markers: {features.markers}")
        print(f"   - Symbols: {features.symbols}")
        print(f"   - Use elements: {features.use_elements}")

        print(f"\n📝 TYPOGRAPHY:")
        print(f"   - Custom fonts: {features.has_custom_fonts}")

        print(f"\n🌐 EXTERNAL RESOURCES:")
        print(f"   - External references: {len(features.external_refs)}")
        if features.external_refs:
            for ref in features.external_refs[:5]:  # Show first 5
                print(f"     • {ref}")
            if len(features.external_refs) > 5:
                print(f"     • ... and {len(features.external_refs) - 5} more")

        # Get recommendations
        recommendations = detector.get_feature_recommendations(features)

        print(f"\n🎯 CONVERSION RECOMMENDATIONS:")
        print(f"=" * 50)

        if recommendations["engines"]:
            print(f"\n🔧 Engine Recommendations:")
            for rec in recommendations["engines"]:
                print(f"   • {rec}")

        if recommendations["preprocessing"]:
            print(f"\n⚙️  Preprocessing Needed:")
            for rec in recommendations["preprocessing"]:
                print(f"   • {rec}")

        if recommendations["fallbacks"]:
            print(f"\n🔄 Fallback Strategies:")
            for rec in recommendations["fallbacks"]:
                print(f"   • {rec}")

        if recommendations["warnings"]:
            print(f"\n⚠️  Warnings:")
            for rec in recommendations["warnings"]:
                print(f"   • {rec}")

        # Complexity assessment
        print(f"\n📈 COMPLEXITY ASSESSMENT:")
        if features.complexity_score < 0.3:
            complexity_level = "LOW"
            complexity_desc = "Simple SVG with basic elements"
        elif features.complexity_score < 0.6:
            complexity_level = "MEDIUM"
            complexity_desc = "Moderate complexity with some advanced features"
        elif features.complexity_score < 0.8:
            complexity_level = "HIGH"
            complexity_desc = "Complex SVG with many advanced features"
        else:
            complexity_level = "VERY HIGH"
            complexity_desc = "Highly complex SVG requiring careful handling"

        print(f"   - Level: {complexity_level}")
        print(f"   - Score: {features.complexity_score:.3f}/1.0")
        print(f"   - Description: {complexity_desc}")

        # Feature summary for quick overview
        all_features = features.get_all_features()
        print(f"\n📋 ALL DETECTED FEATURES ({len(all_features)}):")
        for i, feature in enumerate(all_features):
            if i < 20:  # Show first 20 features
                print(f"   • {feature}")
            elif i == 20:
                print(f"   • ... and {len(all_features) - 20} more features")
                break

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    test_feature_analysis()
