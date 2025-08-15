#!/usr/bin/env python3
"""Visual inspection helper for PNG results."""

import os
from pathlib import Path

def main():
    print("🔍 PNG Results Visual Inspection Guide")
    print("=" * 50)
    
    output_dir = Path("test_output_investigation")
    
    if not output_dir.exists():
        print("❌ Output directory not found. Run test_png_issues.py first.")
        return
    
    png_files = list(output_dir.glob("*.png"))
    
    if not png_files:
        print("❌ No PNG files found in output directory.")
        return
    
    print(f"📁 Found {len(png_files)} PNG files in {output_dir}:")
    
    for png_file in png_files:
        file_size = png_file.stat().st_size
        print(f"   - {png_file.name}: {file_size:,} bytes ({file_size/1024/1024:.1f} MB)")
    
    print(f"\n🎯 Visual Inspection Checklist:")
    print(f"   1. Open each PNG file in an image viewer")
    print(f"   2. Check for scattered elements (especially top-right corner)")
    print(f"   3. Verify font rendering (should use fallback fonts if custom fonts missing)")
    print(f"   4. Confirm all elements are properly positioned")
    print(f"   5. Check color accuracy and gradient rendering")
    print(f"   6. Ensure no missing or corrupted elements")
    
    print(f"\n📋 Expected Results:")
    print(f"   - edited_1_high_dpi_investigation.png: Complex abstract design with gradients")
    print(f"   - edited_2_high_dpi_investigation.png: Document layout with text and logos")
    
    print(f"\n💡 If Issues Found:")
    print(f"   - Scattered elements: Check coordinate transformations")
    print(f"   - Missing fonts: Verify font fallback system")
    print(f"   - Color issues: Check gradient and pattern handling")
    print(f"   - Missing elements: Check clipping path processing")
    
    # Try to open the files if on macOS
    try:
        import subprocess
        import platform
        
        if platform.system() == "Darwin":  # macOS
            print(f"\n🖼️  Opening PNG files for inspection...")
            for png_file in png_files:
                subprocess.run(["open", str(png_file)], check=False)
            print(f"   Files opened in default image viewer")
        else:
            print(f"\n📂 Files location: {output_dir.absolute()}")
            print(f"   Please open the PNG files manually in your image viewer")
            
    except Exception as e:
        print(f"\n📂 Files location: {output_dir.absolute()}")
        print(f"   Please open the PNG files manually: {e}")

if __name__ == "__main__":
    main()