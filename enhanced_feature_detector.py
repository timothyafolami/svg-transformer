#!/usr/bin/env python3
"""Enhanced feature detector that catches all the advanced features we found."""

import re
from pathlib import Path
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.utils.config import DefaultConfigManager

def analyze_advanced_features(svg_file: Path):
    """Analyze advanced features that might be missed."""
    print(f"\n🔬 ENHANCED ANALYSIS: {svg_file.name}")
    print(f"{'='*60}")
    
    # Initialize components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)
    
    try:
        # Parse and analyze
        doc = parser.parse(svg_file)
        features = detector.analyze_features(doc)
        
        # Read raw SVG content for additional analysis
        svg_content = svg_file.read_text()
        
        # Additional feature detection
        additional_features = {}
        
        # 1. Embedded images (data URIs)
        data_uri_images = re.findall(r'data:image/[^"\')\s]+', svg_content)
        additional_features['embedded_images'] = len(data_uri_images)
        
        # 2. Mix-blend-mode usage
        blend_mode_matches = re.findall(r'mix-blend-mode:\s*([^;]+)', svg_content)
        additional_features['blend_modes'] = len(blend_mode_matches)
        
        # 3. Complex path analysis
        path_elements = re.findall(r'd="([^"]+)"', svg_content)
        complex_paths = [p for p in path_elements if len(p) > 100]
        additional_features['complex_paths'] = len(complex_paths)
        additional_features['longest_path'] = max(len(p) for p in path_elements) if path_elements else 0
        
        # 4. Filter effects
        filter_elements = re.findall(r'<(fe\w+)', svg_content)
        additional_features['filter_elements'] = len(set(filter_elements))
        
        # 5. Animation attributes
        animation_attrs = re.findall(r'(animate\w*|begin|dur|repeatCount)', svg_content, re.IGNORECASE)
        additional_features['animation_attributes'] = len(animation_attrs)
        
        # 6. Image elements
        image_elements = re.findall(r'<image[^>]*>', svg_content)
        additional_features['image_elements'] = len(image_elements)
        
        # 7. External references (non-fragment)
        external_refs = []
        href_matches = re.findall(r'(?:href|xlink:href)=["\']([^"\']+)["\']', svg_content)
        for href in href_matches:
            if not href.startswith('#') and not href.startswith('data:'):
                external_refs.append(href)
        additional_features['external_refs'] = len(external_refs)
        
        # 8. CSS properties in style attributes
        style_matches = re.findall(r'style="([^"]*)"', svg_content)
        css_properties = set()
        for style in style_matches:
            props = re.findall(r'([^:;]+):', style)
            css_properties.update(prop.strip() for prop in props)
        additional_features['css_properties'] = len(css_properties)
        
        # Display results
        print(f"📊 STANDARD DETECTION:")
        print(f"   - Elements: {features.element_count:,}")
        print(f"   - Complexity: {features.complexity_score:.3f}")
        print(f"   - Gradients: {len(features.gradients)}")
        print(f"   - Filters: {len(features.filters)}")
        print(f"   - External refs: {len(features.external_refs)}")
        
        print(f"\n🔍 ENHANCED DETECTION:")
        for feature, count in additional_features.items():
            if count > 0:
                print(f"   - {feature.replace('_', ' ').title()}: {count}")
        
        # Calculate enhanced complexity
        enhanced_complexity = features.complexity_score
        enhanced_complexity += additional_features['embedded_images'] * 0.08
        enhanced_complexity += additional_features['blend_modes'] * 0.05
        enhanced_complexity += additional_features['complex_paths'] * 0.001
        enhanced_complexity += additional_features['filter_elements'] * 0.1
        
        print(f"\n📈 COMPLEXITY COMPARISON:")
        print(f"   - Standard: {features.complexity_score:.3f}")
        print(f"   - Enhanced: {min(enhanced_complexity, 1.0):.3f}")
        
        # Recommendations based on findings
        print(f"\n💡 SPECIFIC RECOMMENDATIONS:")
        
        if additional_features['embedded_images'] > 0:
            print(f"   🖼️  {additional_features['embedded_images']} embedded images detected")
            print(f"      → Ensure PNG/JPEG handling in conversion engines")
            print(f"      → Consider image extraction for optimization")
        
        if additional_features['blend_modes'] > 0:
            print(f"   🎨 {additional_features['blend_modes']} blend mode uses detected")
            print(f"      → CSS blend modes may not be supported in all formats")
            print(f"      → Consider fallback rendering strategies")
        
        if additional_features['complex_paths'] > 50:
            print(f"   🛤️  {additional_features['complex_paths']} complex paths detected")
            print(f"      → May impact conversion performance significantly")
            print(f"      → Consider path simplification options")
        
        if additional_features['filter_elements'] > 5:
            print(f"   ✨ {additional_features['filter_elements']} filter types detected")
            print(f"      → Advanced filters may need Cairo engine")
            print(f"      → Test filter accuracy carefully")
        
        return {
            'file': svg_file.name,
            'standard_complexity': features.complexity_score,
            'enhanced_complexity': min(enhanced_complexity, 1.0),
            'critical_features': {
                'embedded_images': additional_features['embedded_images'],
                'blend_modes': additional_features['blend_modes'],
                'complex_paths': additional_features['complex_paths'],
                'filter_elements': additional_features['filter_elements']
            }
        }
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def main():
    """Run enhanced analysis on all SVG files."""
    test_dir = Path("tests")
    svg_files = list(test_dir.glob("*.svg"))
    
    if not svg_files:
        print("No SVG files found")
        return
    
    print(f"🔬 ENHANCED SVG FEATURE ANALYSIS")
    print(f"Analyzing {len(svg_files)} files for advanced features...")
    
    results = []
    for svg_file in sorted(svg_files):
        result = analyze_advanced_features(svg_file)
        if result:
            results.append(result)
    
    # Summary
    if results:
        print(f"\n{'='*80}")
        print(f"📈 ENHANCED ANALYSIS SUMMARY")
        print(f"{'='*80}")
        
        total_embedded = sum(r['critical_features']['embedded_images'] for r in results)
        total_blend_modes = sum(r['critical_features']['blend_modes'] for r in results)
        total_complex_paths = sum(r['critical_features']['complex_paths'] for r in results)
        total_filters = sum(r['critical_features']['filter_elements'] for r in results)
        
        print(f"🎯 CRITICAL FEATURES ACROSS ALL FILES:")
        print(f"   • Embedded images: {total_embedded}")
        print(f"   • Blend mode uses: {total_blend_modes}")
        print(f"   • Complex paths: {total_complex_paths}")
        print(f"   • Filter elements: {total_filters}")
        
        print(f"\n🚨 CONVERSION PRIORITY:")
        priority_files = sorted(results, key=lambda x: x['enhanced_complexity'], reverse=True)
        for i, result in enumerate(priority_files):
            priority = "🔴 HIGH" if result['enhanced_complexity'] > 0.8 else "🟡 MEDIUM" if result['enhanced_complexity'] > 0.5 else "🟢 LOW"
            print(f"   {i+1}. {result['file']}: {priority} ({result['enhanced_complexity']:.3f})")
        
        print(f"\n💡 IMPLEMENTATION RECOMMENDATIONS:")
        if total_embedded > 0:
            print(f"   1. Implement robust data URI handling for {total_embedded} embedded images")
        if total_blend_modes > 0:
            print(f"   2. Add CSS blend mode support/fallbacks for {total_blend_modes} uses")
        if total_complex_paths > 100:
            print(f"   3. Optimize path rendering for {total_complex_paths} complex paths")
        if total_filters > 0:
            print(f"   4. Ensure comprehensive filter support for {total_filters} filter types")

if __name__ == "__main__":
    main()