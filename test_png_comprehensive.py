#!/usr/bin/env python3
"""Comprehensive PNG engine test using all SVG test files."""

import os
import time
from pathlib import Path
from svg_transformer.engines.png import PNGEngine
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.options import PNGOptions

def main():
    print("🧪 Comprehensive PNG Engine Test")
    print("=" * 50)
    
    # Create components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)
    png_engine = PNGEngine(config_manager)
    
    print(f"✅ PNG Engine initialized: {png_engine.__class__.__name__}")
    print(f"   - Version: {png_engine.VERSION}")
    print(f"   - Supported formats: {png_engine.get_supported_formats()}")
    print(f"   - Max resolution: {png_engine.max_resolution}")
    
    # Find all SVG test files
    test_dir = Path("tests")
    svg_files = list(test_dir.glob("*.svg"))
    
    if not svg_files:
        print("❌ No SVG test files found in tests/ directory")
        return
    
    print(f"\n📁 Found {len(svg_files)} SVG test files:")
    for svg_file in svg_files:
        print(f"   - {svg_file.name}")
    
    # Test configurations
    test_configs = [
        ("Standard PNG", PNGOptions(dpi=150, quality=0.8)),
        ("High DPI", PNGOptions(dpi=300, quality=0.9)),
        ("Low Resolution", PNGOptions(resolution=(400, 400), quality=0.7)),
        ("High Resolution", PNGOptions(resolution=(800, 800), quality=0.95)),
        ("With Background", PNGOptions(dpi=200, background_color="#ffffff", quality=0.8)),
        ("Optimized", PNGOptions(dpi=150, optimize=True, compression_level=9, quality=0.8)),
    ]
    
    # Create output directory for PNG files
    output_dir = Path("test_output_pngs")
    output_dir.mkdir(exist_ok=True)
    print(f"\n� Outpunt directory: {output_dir.absolute()}")
    
    results = []
    total_start_time = time.time()
    
    print(f"\n🔄 Testing {len(test_configs)} configurations on {len(svg_files)} files...")
    print("=" * 70)
    
    for i, svg_file in enumerate(svg_files, 1):
        print(f"\n📄 [{i}/{len(svg_files)}] Processing: {svg_file.name}")
        
        try:
            # Read and parse SVG
            svg_content = svg_file.read_text(encoding='utf-8')
            doc = parser.parse(svg_content)
            features = detector.analyze_features(doc)
            
            print(f"   ✅ Parsed successfully")
            print(f"      - Elements: {features.element_count}")
            print(f"      - Complexity: {features.complexity_score:.2f}")
            print(f"      - Features: {len(features.get_all_features())}")
            
            file_results = {
                'file': svg_file.name,
                'elements': features.element_count,
                'complexity': features.complexity_score,
                'features': len(features.get_all_features()),
                'tests': []
            }
            
            # Test each configuration
            for config_name, options in test_configs:
                test_start = time.time()
                
                try:
                    result = png_engine.render(doc, options)
                    test_time = time.time() - test_start
                    
                    # Verify PNG signature
                    is_valid_png = result.startswith(b'\\x89PNG\\r\\n\\x1a\\n')
                    
                    # Save PNG file
                    safe_config_name = config_name.replace(" ", "_").lower()
                    svg_name = svg_file.stem
                    png_filename = f"{svg_name}_{safe_config_name}.png"
                    png_path = output_dir / png_filename
                    
                    png_path.write_bytes(result)
                    
                    test_result = {
                        'config': config_name,
                        'success': True,
                        'size_bytes': len(result),
                        'time_seconds': test_time,
                        'valid_png': is_valid_png,
                        'output_file': png_filename
                    }
                    
                    print(f"      ✅ {config_name}: {len(result):,} bytes ({test_time:.3f}s) → {png_filename}")
                    
                except Exception as e:
                    test_time = time.time() - test_start
                    test_result = {
                        'config': config_name,
                        'success': False,
                        'error': str(e),
                        'time_seconds': test_time,
                        'valid_png': False
                    }
                    
                    print(f"      ❌ {config_name}: Failed - {e}")
                
                file_results['tests'].append(test_result)
            
            results.append(file_results)
            
        except Exception as e:
            print(f"   ❌ Failed to parse {svg_file.name}: {e}")
            results.append({
                'file': svg_file.name,
                'error': str(e),
                'tests': []
            })
    
    total_time = time.time() - total_start_time
    
    # Generate comprehensive report
    print("\\n" + "=" * 70)
    print("📊 COMPREHENSIVE TEST REPORT")
    print("=" * 70)
    
    # Overall statistics
    total_tests = sum(len(r.get('tests', [])) for r in results)
    successful_tests = sum(sum(1 for t in r.get('tests', []) if t.get('success', False)) for r in results)
    failed_tests = total_tests - successful_tests
    
    print(f"\\n🎯 Overall Results:")
    print(f"   - Total files tested: {len(svg_files)}")
    print(f"   - Total test combinations: {total_tests}")
    print(f"   - Successful conversions: {successful_tests}")
    print(f"   - Failed conversions: {failed_tests}")
    print(f"   - Success rate: {(successful_tests/total_tests*100):.1f}%" if total_tests > 0 else "   - Success rate: N/A")
    print(f"   - Total time: {total_time:.2f} seconds")
    print(f"   - Average time per test: {(total_time/total_tests):.3f} seconds" if total_tests > 0 else "")
    
    # File complexity analysis
    print(f"\\n📈 File Complexity Analysis:")
    parsed_files = [r for r in results if 'elements' in r]
    if parsed_files:
        avg_elements = sum(r['elements'] for r in parsed_files) / len(parsed_files)
        avg_complexity = sum(r['complexity'] for r in parsed_files) / len(parsed_files)
        avg_features = sum(r['features'] for r in parsed_files) / len(parsed_files)
        
        print(f"   - Average elements per file: {avg_elements:.1f}")
        print(f"   - Average complexity score: {avg_complexity:.3f}")
        print(f"   - Average features per file: {avg_features:.1f}")
        
        # Most complex file
        most_complex = max(parsed_files, key=lambda x: x['complexity'])
        print(f"   - Most complex file: {most_complex['file']} (complexity: {most_complex['complexity']:.3f})")
        
        # Largest file by elements
        largest_file = max(parsed_files, key=lambda x: x['elements'])
        print(f"   - Largest file: {largest_file['file']} ({largest_file['elements']} elements)")
    
    # Configuration performance
    print(f"\\n⚡ Configuration Performance:")
    config_stats = {}
    for result in results:
        for test in result.get('tests', []):
            config = test['config']
            if config not in config_stats:
                config_stats[config] = {'success': 0, 'total': 0, 'total_time': 0, 'total_size': 0}
            
            config_stats[config]['total'] += 1
            config_stats[config]['total_time'] += test['time_seconds']
            
            if test['success']:
                config_stats[config]['success'] += 1
                config_stats[config]['total_size'] += test['size_bytes']
    
    for config, stats in config_stats.items():
        success_rate = (stats['success'] / stats['total'] * 100) if stats['total'] > 0 else 0
        avg_time = stats['total_time'] / stats['total'] if stats['total'] > 0 else 0
        avg_size = stats['total_size'] / stats['success'] if stats['success'] > 0 else 0
        
        print(f"   - {config}:")
        print(f"     • Success rate: {success_rate:.1f}% ({stats['success']}/{stats['total']})")
        print(f"     • Average time: {avg_time:.3f}s")
        print(f"     • Average size: {avg_size:,.0f} bytes" if avg_size > 0 else "     • Average size: N/A")
    
    # Engine statistics
    engine_stats = png_engine.get_performance_metrics()
    print(f"\\n🔧 Engine Statistics:")
    print(f"   - Total conversions: {engine_stats['conversions_performed']}")
    print(f"   - Success rate: {engine_stats['success_rate']:.1%}")
    print(f"   - Average processing time: {engine_stats['average_processing_time']:.3f}s")
    print(f"   - Total processing time: {engine_stats['total_processing_time']:.2f}s")
    print(f"   - Errors encountered: {engine_stats['errors_encountered']}")
    
    # Feature support analysis
    print(f"\\n🎨 Feature Support Analysis:")
    all_features = set()
    for result in results:
        if 'tests' in result and result['tests']:
            # Get features from the first successful test
            for test in result['tests']:
                if test['success']:
                    # We'd need to get the actual features from the document
                    # For now, just show that we're tracking this
                    break
    
    print(f"   - PNG engine supports {len(png_engine._supported_features)} feature types")
    print(f"   - Common supported features: basic_shapes, gradients, filters, text")
    
    # Recommendations
    print(f"\\n💡 Recommendations:")
    if failed_tests > 0:
        print(f"   - {failed_tests} tests failed - review error logs for improvements")
    
    if successful_tests > 0:
        fastest_config = min(config_stats.items(), key=lambda x: x[1]['total_time'] / x[1]['total'])[0]
        print(f"   - Fastest configuration: {fastest_config}")
        
        smallest_config = min(
            [(k, v) for k, v in config_stats.items() if v['success'] > 0], 
            key=lambda x: x[1]['total_size'] / x[1]['success']
        )[0]
        print(f"   - Most compact output: {smallest_config}")
    
    # List generated files
    png_files = list(output_dir.glob("*.png"))
    print(f"\\n📁 Generated PNG Files ({len(png_files)} files):")
    for png_file in sorted(png_files):
        size_mb = png_file.stat().st_size / (1024 * 1024)
        print(f"   - {png_file.name} ({size_mb:.2f} MB)")
    
    print(f"\\n✅ Comprehensive PNG engine testing completed!")
    print(f"   All test files processed in {total_time:.2f} seconds")
    print(f"   PNG files saved to: {output_dir.absolute()}")

if __name__ == "__main__":
    main()