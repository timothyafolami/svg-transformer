#!/usr/bin/env python3
"""Deep analysis of SVG files to detect all possible components."""

import re
from pathlib import Path
from collections import Counter, defaultdict
from xml.etree.ElementTree import fromstring
from svg_transformer.core.parser import SVGParser
from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.utils.config import DefaultConfigManager

def deep_analyze_svg_file(svg_file: Path):
    """Perform deep analysis of a single SVG file."""
    print(f"\n{'='*80}")
    print(f"🔬 DEEP ANALYSIS: {svg_file.name}")
    print(f"{'='*80}")
    
    # Initialize components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    detector = SVGFeatureDetector(config_manager)
    
    try:
        # Parse and analyze
        doc = parser.parse(svg_file)
        features = detector.analyze_features(doc)
        
        print(f"📊 BASIC STATS:")
        print(f"   - File size: {svg_file.stat().st_size:,} bytes")
        print(f"   - Elements: {features.element_count:,}")
        print(f"   - Nesting depth: {features.max_nesting_depth}")
        print(f"   - Complexity: {features.complexity_score:.3f}")
        
        # Deep element analysis
        print(f"\n🧬 ELEMENT BREAKDOWN:")
        element_counts = Counter()
        attribute_counts = Counter()
        style_properties = Counter()
        unique_attributes = set()
        
        for elem in doc.root.iter():
            # Count elements by tag
            tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
            element_counts[tag] += 1
            
            # Count attributes
            for attr_name, attr_value in elem.attrib.items():
                attr_name = attr_name.split('}')[-1] if '}' in attr_name else attr_name
                attribute_counts[attr_name] += 1
                unique_attributes.add(attr_name)
                
                # Analyze style attributes
                if attr_name == 'style' and attr_value:
                    style_props = re.findall(r'([^:;]+):', attr_value)
                    for prop in style_props:
                        style_properties[prop.strip()] += 1
        
        # Show top elements
        print(f"   Top elements:")
        for elem, count in element_counts.most_common(10):
            print(f"     • {elem}: {count}")
        
        # Show unique attributes
        print(f"\n🏷️  ATTRIBUTES FOUND ({len(unique_attributes)}):")
        sorted_attrs = sorted(unique_attributes)
        for i, attr in enumerate(sorted_attrs):
            if i < 20:  # Show first 20
                count = attribute_counts[attr]
                print(f"     • {attr}: {count} uses")
            elif i == 20:
                print(f"     • ... and {len(sorted_attrs) - 20} more attributes")
                break
        
        # Show style properties
        if style_properties:
            print(f"\n🎨 CSS PROPERTIES IN STYLES ({len(style_properties)}):")
            for prop, count in style_properties.most_common(15):
                print(f"     • {prop}: {count} uses")
        
        # Check for specific advanced features
        print(f"\n🔍 ADVANCED FEATURE DETECTION:")
        
        # Check for images
        image_elements = [elem for elem in doc.root.iter() if elem.tag.endswith('image')]
        if image_elements:
            print(f"   📷 Images found: {len(image_elements)}")
            for img in image_elements[:3]:  # Show first 3
                href = img.get('href') or img.get('{http://www.w3.org/1999/xlink}href', 'No href')
                print(f"     • {href[:50]}{'...' if len(href) > 50 else ''}")
        
        # Check for embedded fonts
        font_faces = []
        for elem in doc.root.iter():
            if elem.tag.endswith('style') and elem.text:
                font_face_matches = re.findall(r'@font-face\s*{[^}]+}', elem.text, re.IGNORECASE)
                font_faces.extend(font_face_matches)
        
        if font_faces:
            print(f"   🔤 Font faces found: {len(font_faces)}")
            for font in font_faces[:2]:  # Show first 2
                print(f"     • {font[:60]}...")
        
        # Check for complex paths
        complex_paths = []
        for elem in doc.root.iter():
            if elem.tag.endswith('path'):
                d = elem.get('d', '')
                if len(d) > 100:  # Long path data
                    complex_paths.append(d)
        
        if complex_paths:
            print(f"   🛤️  Complex paths: {len(complex_paths)}")
            print(f"     • Longest path: {len(max(complex_paths, key=len))} characters")
        
        # Check for nested SVGs
        nested_svgs = [elem for elem in doc.root.iter() if elem.tag.endswith('svg') and elem != doc.root]
        if nested_svgs:
            print(f"   🔄 Nested SVGs: {len(nested_svgs)}")
        
        # Check for foreign objects
        foreign_objects = [elem for elem in doc.root.iter() if elem.tag.endswith('foreignObject')]
        if foreign_objects:
            print(f"   🌐 Foreign objects: {len(foreign_objects)}")
        
        # Check for specific filter types
        filter_elements = [elem for elem in doc.root.iter() if elem.tag.startswith('{http://www.w3.org/2000/svg}fe') or elem.tag.startswith('fe')]
        if filter_elements:
            filter_types = Counter()
            for elem in filter_elements:
                tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
                filter_types[tag] += 1
            
            print(f"   ✨ Filter elements: {len(filter_elements)}")
            for filter_type, count in filter_types.most_common(5):
                print(f"     • {filter_type}: {count}")
        
        # Check for data URIs
        data_uris = []
        svg_content = svg_file.read_text()
        data_uri_matches = re.findall(r'data:[^"\')\s]+', svg_content)
        if data_uri_matches:
            print(f"   📦 Data URIs found: {len(data_uri_matches)}")
            for uri in data_uri_matches[:3]:  # Show first 3
                print(f"     • {uri[:50]}...")
        
        # Check for external references
        external_refs = []
        href_pattern = re.compile(r'(?:href|xlink:href)=["\']([^"\']+)["\']')
        for match in href_pattern.finditer(svg_content):
            url = match.group(1)
            if not url.startswith('#') and not url.startswith('data:'):
                external_refs.append(url)
        
        if external_refs:
            print(f"   🔗 External references: {len(external_refs)}")
            for ref in external_refs[:3]:  # Show first 3
                print(f"     • {ref}")
        
        # Check for JavaScript
        script_elements = [elem for elem in doc.root.iter() if elem.tag.endswith('script')]
        if script_elements:
            print(f"   📜 Script elements: {len(script_elements)}")
        
        # Check for event handlers
        event_attrs = []
        for elem in doc.root.iter():
            for attr in elem.attrib:
                if attr.startswith('on'):  # onclick, onmouseover, etc.
                    event_attrs.append(attr)
        
        if event_attrs:
            event_counter = Counter(event_attrs)
            print(f"   🎯 Event handlers: {len(event_attrs)}")
            for event, count in event_counter.most_common(5):
                print(f"     • {event}: {count}")
        
        # Check for animations
        animation_elements = [elem for elem in doc.root.iter() 
                            if elem.tag.endswith(('animate', 'animateTransform', 'animateMotion', 'set'))]
        if animation_elements:
            print(f"   🎬 Animation elements: {len(animation_elements)}")
        
        # Check for SMIL animations in attributes
        smil_attrs = []
        for elem in doc.root.iter():
            for attr_name, attr_value in elem.attrib.items():
                if any(keyword in attr_value.lower() for keyword in ['animate', 'begin', 'dur', 'repeatcount']):
                    smil_attrs.append((attr_name, attr_value[:30]))
        
        if smil_attrs:
            print(f"   🎭 SMIL animation attributes: {len(smil_attrs)}")
        
        # Summary of potential issues
        print(f"\n⚠️  POTENTIAL CONVERSION CHALLENGES:")
        challenges = []
        
        if len(complex_paths) > 10:
            challenges.append(f"Many complex paths ({len(complex_paths)}) - may impact performance")
        
        if features.complexity_score > 0.8:
            challenges.append("Very high complexity score - needs careful handling")
        
        if len(filter_elements) > 5:
            challenges.append(f"Many filter effects ({len(filter_elements)}) - may need fallbacks")
        
        if nested_svgs:
            challenges.append("Nested SVGs - may need flattening")
        
        if foreign_objects:
            challenges.append("Foreign objects - may not convert properly")
        
        if external_refs:
            challenges.append("External references - need resolution")
        
        if not challenges:
            challenges.append("No major challenges detected")
        
        for challenge in challenges:
            print(f"   • {challenge}")
        
        return {
            'file': svg_file.name,
            'elements': features.element_count,
            'complexity': features.complexity_score,
            'unique_attributes': len(unique_attributes),
            'style_properties': len(style_properties),
            'images': len(image_elements),
            'filters': len(filter_elements),
            'external_refs': len(external_refs),
            'challenges': len([c for c in challenges if c != "No major challenges detected"])
        }
        
    except Exception as e:
        print(f"❌ Error analyzing {svg_file.name}: {e}")
        return None

def main():
    """Analyze all SVG files in the tests directory."""
    test_dir = Path("tests")
    svg_files = list(test_dir.glob("*.svg"))
    
    if not svg_files:
        print("No SVG files found in tests directory")
        return
    
    print(f"🔬 DEEP SVG ANALYSIS")
    print(f"Found {len(svg_files)} SVG files to analyze")
    
    results = []
    for svg_file in sorted(svg_files):
        result = deep_analyze_svg_file(svg_file)
        if result:
            results.append(result)
    
    # Overall summary
    if results:
        print(f"\n{'='*80}")
        print(f"📈 COMPREHENSIVE SUMMARY")
        print(f"{'='*80}")
        
        total_elements = sum(r['elements'] for r in results)
        avg_complexity = sum(r['complexity'] for r in results) / len(results)
        total_challenges = sum(r['challenges'] for r in results)
        
        print(f"✅ Files analyzed: {len(results)}")
        print(f"📊 Total elements: {total_elements:,}")
        print(f"🎯 Average complexity: {avg_complexity:.3f}")
        print(f"⚠️  Total challenges: {total_challenges}")
        
        print(f"\n🏆 MOST COMPLEX FILES:")
        sorted_results = sorted(results, key=lambda x: x['complexity'], reverse=True)
        for i, result in enumerate(sorted_results[:3]):
            print(f"   {i+1}. {result['file']}: {result['complexity']:.3f} complexity")
        
        print(f"\n🔍 FEATURE DISTRIBUTION:")
        total_images = sum(r['images'] for r in results)
        total_filters = sum(r['filters'] for r in results)
        total_external = sum(r['external_refs'] for r in results)
        
        print(f"   • Images across all files: {total_images}")
        print(f"   • Filter elements: {total_filters}")
        print(f"   • External references: {total_external}")
        
        if total_challenges > 0:
            print(f"\n🚨 RECOMMENDATION:")
            print(f"   Your SVG files contain {total_challenges} potential conversion challenges.")
            print(f"   Consider implementing additional fallback mechanisms and testing")
            print(f"   conversion accuracy carefully with these complex files.")
        else:
            print(f"\n✅ GOOD NEWS:")
            print(f"   Your SVG files appear to be well-structured for conversion!")

if __name__ == "__main__":
    main()