#!/usr/bin/env python3
"""Test the SVG parser with real SVG files."""

from pathlib import Path
from svg_transformer.core.parser import SVGParser
from svg_transformer.utils.config import DefaultConfigManager

def test_real_svg_parsing():
    """Test parsing a real SVG file."""
    # Initialize parser
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    
    # Test with the real SVG file
    svg_file = Path("tests/edited_1.svg")
    
    if not svg_file.exists():
        print(f"SVG file not found: {svg_file}")
        return
    
    print(f"Testing parser with: {svg_file}")
    print(f"File size: {svg_file.stat().st_size:,} bytes")
    
    try:
        # Parse the SVG
        doc = parser.parse(svg_file)
        
        print("✅ Parsing successful!")
        print(f"   - Root element: {doc.root.tag}")
        print(f"   - Dimensions: {doc.dimensions.width if doc.dimensions else 'None'} x {doc.dimensions.height if doc.dimensions else 'None'}")
        print(f"   - ViewBox: {doc.viewbox.to_string() if doc.viewbox else 'None'}")
        print(f"   - External references: {len(doc.external_refs)}")
        print(f"   - Has styles: {doc.styles.has_styles() if doc.styles else False}")
        print(f"   - Parse time: {doc.metadata.parse_time:.3f}s")
        
        # Validate the document
        result = parser.validate(doc)
        
        print(f"\n✅ Validation completed!")
        print(f"   - Valid: {result.is_valid}")
        print(f"   - Errors: {len(result.errors)}")
        print(f"   - Warnings: {len(result.warnings)}")
        
        if result.errors:
            print("   Errors:")
            for error in result.errors[:3]:  # Show first 3 errors
                print(f"     - {error}")
        
        if result.warnings:
            print("   Warnings:")
            for warning in result.warnings[:3]:  # Show first 3 warnings
                print(f"     - {warning}")
        
        # Test feature summary
        if doc.features:
            summary = doc.get_feature_summary()
            print(f"\n📊 Feature Summary:")
            print(f"   - Element count: {summary.get('element_count', 'Unknown')}")
            print(f"   - Complexity score: {summary.get('complexity_score', 0):.2f}")
            print(f"   - Has gradients: {summary.get('gradients_count', 0) > 0}")
            print(f"   - Has filters: {summary.get('filters_count', 0) > 0}")
            print(f"   - Has animations: {summary.get('animations_count', 0) > 0}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_real_svg_parsing()