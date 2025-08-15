#!/usr/bin/env python3
"""Focused PNG engine test to investigate rendering issues."""

import os
import time
from pathlib import Path
from svg_transformer.engines.png import PNGEngine
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.options import PNGOptions

def main():
    print("🔍 PNG Engine Issue Investigation")
    print("=" * 50)
    
    # Create components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)
    png_engine = PNGEngine(config_manager)
    
    # Focus on the problematic files
    test_files = ["tests/edited_1.svg", "tests/edited_2.svg"]
    
    # Create output directory
    output_dir = Path("test_output_investigation")
    output_dir.mkdir(exist_ok=True)
    
    print(f"📁 Output directory: {output_dir.absolute()}")
    
    for svg_file_path in test_files:
        svg_file = Path(svg_file_path)
        if not svg_file.exists():
            print(f"❌ File not found: {svg_file}")
            continue
            
        print(f"\n🔍 Investigating: {svg_file.name}")
        
        try:
            # Read and parse SVG
            svg_content = svg_file.read_text(encoding='utf-8')
            print(f"   📄 SVG content length: {len(svg_content):,} characters")
            
            doc = parser.parse(svg_content)
            features = detector.analyze_features(doc)
            
            print(f"   ✅ Parsed successfully")
            print(f"      - Elements: {features.element_count}")
            print(f"      - Complexity: {features.complexity_score:.2f}")
            print(f"      - Features: {features.get_all_features()}")
            
            # Check for specific problematic elements
            print(f"   🔍 Analyzing SVG structure:")
            
            # Look for font-family usage
            font_families = []
            if 'font-family' in svg_content:
                import re
                font_matches = re.findall(r'font-family="([^"]*)"', svg_content)
                font_families = list(set(font_matches))
                print(f"      - Font families found: {font_families}")
            else:
                print(f"      - No font-family attributes found")
            
            # Look for clipping paths
            if 'clip-path' in svg_content:
                clip_matches = re.findall(r'clip-path="([^"]*)"', svg_content)
                print(f"      - Clipping paths: {len(clip_matches)} found")
            
            # Look for transforms
            if 'transform' in svg_content:
                transform_matches = re.findall(r'transform="([^"]*)"', svg_content)
                print(f"      - Transforms: {len(transform_matches)} found")
            
            # Look for viewBox and dimensions
            if doc.viewbox:
                print(f"      - ViewBox: {doc.viewbox.x}, {doc.viewbox.y}, {doc.viewbox.width}, {doc.viewbox.height}")
            if doc.dimensions:
                unit = getattr(doc.dimensions, 'unit', 'px')
                print(f"      - Dimensions: {doc.dimensions.width}x{doc.dimensions.height} {unit}")
            
            # Test high DPI rendering only
            print(f"   🎨 Rendering High DPI PNG...")
            start_time = time.time()
            
            options = PNGOptions(
                dpi=300,
                quality=0.9,
                preserve_aspect_ratio=True,
                antialiasing=True,
                subpixel_rendering=True
            )
            
            result = png_engine.render(doc, options)
            render_time = time.time() - start_time
            
            # Save the result
            output_file = output_dir / f"{svg_file.stem}_high_dpi_investigation.png"
            output_file.write_bytes(result)
            
            print(f"   ✅ Rendered successfully:")
            print(f"      - Size: {len(result):,} bytes")
            print(f"      - Time: {render_time:.3f} seconds")
            print(f"      - Saved to: {output_file.name}")
            
            # Verify PNG signature
            png_signature = b'\x89PNG\r\n\x1a\n'
            if result.startswith(png_signature):
                print(f"      - ✅ Valid PNG signature")
            else:
                print(f"      - ❌ Invalid PNG signature")
                print(f"        Expected: {png_signature}")
                print(f"        Got: {result[:8]}")
            
            # Additional analysis for the problematic file
            if svg_file.name == "edited_1.svg":
                print(f"   🔍 Special analysis for edited_1.svg (scattered elements issue):")
                
                # Check for specific elements that might be causing issues
                if '<g id="Group' in svg_content:
                    group_count = svg_content.count('<g id="Group')
                    print(f"      - Group elements: {group_count}")
                
                if 'gradientUnits' in svg_content:
                    print(f"      - Contains gradient units (potential coordinate issue)")
                
                if 'userSpaceOnUse' in svg_content:
                    print(f"      - Uses userSpaceOnUse (coordinate system issue)")
                
                # Look for elements with large coordinates
                import re
                coord_pattern = r'[xy][12]?="([0-9.]+)"'
                coords = re.findall(coord_pattern, svg_content)
                if coords:
                    max_coord = max(float(c) for c in coords if c.replace('.', '').isdigit())
                    print(f"      - Maximum coordinate found: {max_coord}")
                    if max_coord > 2000:
                        print(f"      - ⚠️  Large coordinates detected - potential clipping issue")
            
        except Exception as e:
            print(f"   ❌ Error processing {svg_file.name}: {e}")
            import traceback
            traceback.print_exc()
    
    print(f"\n💡 Investigation Summary:")
    print(f"   1. Check the generated PNG files for visual issues")
    print(f"   2. Font rendering issues may be due to missing system fonts")
    print(f"   3. Coordinate/clipping issues may need SVG preprocessing")
    print(f"   4. Files saved to: {output_dir.absolute()}")
    
    print(f"\n🔧 Potential Solutions:")
    print(f"   - Font issues: Ensure system has required fonts or use font fallbacks")
    print(f"   - Coordinate issues: Check viewBox and coordinate transformations")
    print(f"   - Clipping issues: Verify clip-path definitions and references")

if __name__ == "__main__":
    main()