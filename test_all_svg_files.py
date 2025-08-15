#!/usr/bin/env python3
"""Test feature analysis on all available SVG files."""

from pathlib import Path
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.utils.config import DefaultConfigManager

def analyze_svg_file(file_path: Path, parser: SVGParser, detector: SVGFeatureDetector):
    """Analyze a single SVG file."""
    print(f"\n{'='*80}")
    print(f"📄 ANALYZING: {file_path.name}")
    print(f"{'='*80}")
    print(f"File size: {file_path.stat().st_size:,} bytes")
    
    try:
        # Parse and analyze
        doc = parser.parse(file_path)
        features = detector.analyze_features(doc)
        
        print(f"✅ Analysis successful!")
        
        # Quick summary
        print(f"\n📊 QUICK SUMMARY:")
        print(f"   - Elements: {features.element_count:,}")
        print(f"   - Complexity: {features.complexity_score:.3f}")
        print(f"   - Nesting depth: {features.max_nesting_depth}")
        
        # Feature counts
        feature_counts = {
            'Gradients': len(features.gradients),
            'Patterns': len(features.patterns), 
            'Filters': len(features.filters),
            'Animations': len(features.animations),
            'External refs': len(features.external_refs)
        }
        
        print(f"\n🎨 FEATURE COUNTS:")
        for feature, count in feature_counts.items():
            print(f"   - {feature}: {count}")
        
        # Boolean features
        bool_features = {
            'Basic shapes': features.basic_shapes,
            'Text elements': features.text_elements,
            'Transformations': features.transformations,
            'Masks': features.masks,
            'Clipping paths': features.clipping_paths,
            'Markers': features.markers,
            'Symbols': features.symbols,
            'Use elements': features.use_elements,
            'Scripts': features.scripts,
            'Custom fonts': features.has_custom_fonts,
            'ViewBox': features.has_viewbox
        }
        
        print(f"\n🔧 FEATURES PRESENT:")
        present_features = [name for name, present in bool_features.items() if present]
        for feature in present_features:
            print(f"   ✓ {feature}")
        
        if len(present_features) < len(bool_features):
            print(f"\n❌ FEATURES ABSENT:")
            absent_features = [name for name, present in bool_features.items() if not present]
            for feature in absent_features[:5]:  # Show first 5
                print(f"   ✗ {feature}")
            if len(absent_features) > 5:
                print(f"   ✗ ... and {len(absent_features) - 5} more")
        
        # Specific feature details
        if features.gradients:
            print(f"\n🌈 GRADIENT TYPES:")
            for grad in features.gradients:
                print(f"   • {grad}")
        
        if features.patterns:
            print(f"\n🎨 PATTERN TYPES:")
            for pattern in features.patterns:
                print(f"   • {pattern}")
        
        if features.filters:
            print(f"\n✨ FILTER TYPES:")
            for filter_type in features.filters:
                print(f"   • {filter_type}")
        
        # Get recommendations
        recommendations = detector.get_feature_recommendations(features)
        
        if any(recommendations.values()):
            print(f"\n💡 RECOMMENDATIONS:")
            for category, recs in recommendations.items():
                if recs:
                    print(f"   {category.upper()}:")
                    for rec in recs:
                        print(f"     • {rec}")
        
        return {
            'file': file_path.name,
            'size': file_path.stat().st_size,
            'elements': features.element_count,
            'complexity': features.complexity_score,
            'features': features,
            'success': True
        }
        
    except Exception as e:
        print(f"❌ Error analyzing {file_path.name}: {e}")
        return {
            'file': file_path.name,
            'size': file_path.stat().st_size,
            'success': False,
            'error': str(e)
        }

def main():
    """Analyze all SVG files in the tests directory."""
    # Initialize components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)
    
    # Find all SVG files
    test_dir = Path("tests")
    svg_files = list(test_dir.glob("*.svg"))
    
    if not svg_files:
        print("No SVG files found in tests directory")
        return
    
    print(f"🔍 Found {len(svg_files)} SVG files to analyze")
    
    results = []
    
    # Analyze each file
    for svg_file in sorted(svg_files):
        result = analyze_svg_file(svg_file, parser, detector)
        results.append(result)
    
    # Summary report
    print(f"\n{'='*80}")
    print(f"📈 OVERALL SUMMARY")
    print(f"{'='*80}")
    
    successful = [r for r in results if r['success']]
    failed = [r for r in results if not r['success']]
    
    print(f"✅ Successfully analyzed: {len(successful)}/{len(results)} files")
    if failed:
        print(f"❌ Failed to analyze: {len(failed)} files")
        for fail in failed:
            print(f"   • {fail['file']}: {fail['error']}")
    
    if successful:
        # Statistics
        total_elements = sum(r['elements'] for r in successful)
        avg_complexity = sum(r['complexity'] for r in successful) / len(successful)
        max_complexity = max(r['complexity'] for r in successful)
        min_complexity = min(r['complexity'] for r in successful)
        
        print(f"\n📊 STATISTICS:")
        print(f"   - Total elements across all files: {total_elements:,}")
        print(f"   - Average complexity: {avg_complexity:.3f}")
        print(f"   - Complexity range: {min_complexity:.3f} - {max_complexity:.3f}")
        
        # Most complex file
        most_complex = max(successful, key=lambda x: x['complexity'])
        print(f"   - Most complex file: {most_complex['file']} ({most_complex['complexity']:.3f})")
        
        # Feature prevalence
        print(f"\n🎯 FEATURE PREVALENCE:")
        feature_stats = {}
        
        for result in successful:
            features = result['features']
            
            # Count boolean features
            bool_features = {
                'Basic shapes': features.basic_shapes,
                'Text elements': features.text_elements,
                'Transformations': features.transformations,
                'Masks': features.masks,
                'Clipping paths': features.clipping_paths,
                'Markers': features.markers,
                'Symbols': features.symbols,
                'Use elements': features.use_elements,
                'Scripts': features.scripts,
                'Custom fonts': features.has_custom_fonts,
                'ViewBox': features.has_viewbox
            }
            
            for feature, present in bool_features.items():
                if feature not in feature_stats:
                    feature_stats[feature] = 0
                if present:
                    feature_stats[feature] += 1
            
            # Count list features
            list_features = {
                'Gradients': len(features.gradients) > 0,
                'Patterns': len(features.patterns) > 0,
                'Filters': len(features.filters) > 0,
                'Animations': len(features.animations) > 0,
                'External refs': len(features.external_refs) > 0
            }
            
            for feature, present in list_features.items():
                if feature not in feature_stats:
                    feature_stats[feature] = 0
                if present:
                    feature_stats[feature] += 1
        
        # Sort by prevalence
        sorted_features = sorted(feature_stats.items(), key=lambda x: x[1], reverse=True)
        
        for feature, count in sorted_features:
            percentage = (count / len(successful)) * 100
            print(f"   - {feature}: {count}/{len(successful)} files ({percentage:.1f}%)")

if __name__ == "__main__":
    main()