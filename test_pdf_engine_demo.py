#!/usr/bin/env python3
"""Demo script for PDF engine functionality."""

from xml.etree.ElementTree import Element, SubElement, tostring
from unittest.mock import Mock, patch
from svg_transformer.engines.pdf import PDFEngine
from svg_transformer.models.document import SVGDocument, Dimensions
from svg_transformer.models.options import PDFOptions
from svg_transformer.models.results import FeatureSet


def create_sample_svg_document():
    """Create a comprehensive sample SVG document."""
    # Create root SVG element
    root = Element('svg')
    root.set('xmlns', 'http://www.w3.org/2000/svg')
    root.set('width', '400')
    root.set('height', '300')
    root.set('viewBox', '0 0 400 300')
    
    # Add title
    title = SubElement(root, 'title')
    title.text = 'PDF Engine Demo'
    
    # Add description
    desc = SubElement(root, 'desc')
    desc.text = 'Demonstration of SVG to PDF conversion capabilities'
    
    # Add defs section with gradient
    defs = SubElement(root, 'defs')
    
    # Linear gradient
    gradient = SubElement(defs, 'linearGradient')
    gradient.set('id', 'grad1')
    gradient.set('x1', '0%')
    gradient.set('y1', '0%')
    gradient.set('x2', '100%')
    gradient.set('y2', '0%')
    
    stop1 = SubElement(gradient, 'stop')
    stop1.set('offset', '0%')
    stop1.set('stop-color', '#ff6b6b')
    
    stop2 = SubElement(gradient, 'stop')
    stop2.set('offset', '100%')
    stop2.set('stop-color', '#4ecdc4')
    
    # Add various shapes
    
    # Rectangle with gradient fill
    rect1 = SubElement(root, 'rect')
    rect1.set('x', '20')
    rect1.set('y', '20')
    rect1.set('width', '150')
    rect1.set('height', '80')
    rect1.set('fill', 'url(#grad1)')
    rect1.set('stroke', '#333')
    rect1.set('stroke-width', '2')
    rect1.set('rx', '10')
    
    # Circle
    circle = SubElement(root, 'circle')
    circle.set('cx', '300')
    circle.set('cy', '60')
    circle.set('r', '40')
    circle.set('fill', '#ff9f43')
    circle.set('stroke', '#ee5a24')
    circle.set('stroke-width', '3')
    
    # Ellipse
    ellipse = SubElement(root, 'ellipse')
    ellipse.set('cx', '100')
    ellipse.set('cy', '180')
    ellipse.set('rx', '60')
    ellipse.set('ry', '30')
    ellipse.set('fill', '#a55eea')
    ellipse.set('opacity', '0.8')
    
    # Line
    line = SubElement(root, 'line')
    line.set('x1', '200')
    line.set('y1', '120')
    line.set('x2', '350')
    line.set('y2', '180')
    line.set('stroke', '#2d3436')
    line.set('stroke-width', '4')
    line.set('stroke-linecap', 'round')
    
    # Polyline
    polyline = SubElement(root, 'polyline')
    polyline.set('points', '20,220 60,200 100,240 140,200 180,220')
    polyline.set('fill', 'none')
    polyline.set('stroke', '#00b894')
    polyline.set('stroke-width', '3')
    
    # Polygon
    polygon = SubElement(root, 'polygon')
    polygon.set('points', '250,200 280,160 320,160 350,200 320,240 280,240')
    polygon.set('fill', '#fd79a8')
    polygon.set('stroke', '#e84393')
    polygon.set('stroke-width', '2')
    
    # Text elements
    text1 = SubElement(root, 'text')
    text1.set('x', '20')
    text1.set('y', '280')
    text1.set('font-family', 'Arial, sans-serif')
    text1.set('font-size', '16')
    text1.set('fill', '#2d3436')
    text1.text = 'Vector Graphics in PDF'
    
    text2 = SubElement(root, 'text')
    text2.set('x', '250')
    text2.set('y', '280')
    text2.set('font-family', 'Times, serif')
    text2.set('font-size', '14')
    text2.set('fill', '#636e72')
    text2.set('font-style', 'italic')
    text2.text = 'Scalable & Searchable'
    
    # Group with transform
    group = SubElement(root, 'g')
    group.set('transform', 'translate(200, 120) rotate(15)')
    
    group_rect = SubElement(group, 'rect')
    group_rect.set('x', '0')
    group_rect.set('y', '0')
    group_rect.set('width', '80')
    group_rect.set('height', '40')
    group_rect.set('fill', '#74b9ff')
    group_rect.set('stroke', '#0984e3')
    group_rect.set('stroke-width', '2')
    
    group_text = SubElement(group, 'text')
    group_text.set('x', '40')
    group_text.set('y', '25')
    group_text.set('text-anchor', 'middle')
    group_text.set('font-size', '12')
    group_text.set('fill', 'white')
    group_text.text = 'Rotated'
    
    # Create SVG document
    doc = SVGDocument(root=root)
    doc.dimensions = Dimensions(width=400, height=300, units='px')
    doc.is_parsed = True
    doc.features = FeatureSet(
        basic_shapes=True,
        text_elements=True,
        transformations=True,
        gradients=['linearGradient'],
        element_count=15,
        complexity_score=0.6
    )
    
    return doc


def demo_pdf_engine():
    """Demonstrate PDF engine functionality."""
    print("🎨 SVG to PDF Engine Demo")
    print("=" * 50)
    
    # Create mock config manager
    config_manager = Mock()
    config_manager.get = Mock(side_effect=lambda key, default=None: {
        'pdf.default_page_size': 'A4',
        'pdf.default_dpi': 72,
        'pdf.preserve_aspect_ratio': True,
        'pdf.embed_fonts': True,
        'pdf.vector_precision': 2,
        'pdf.optimize_paths': True,
        'performance.max_processing_time': 300,
        'performance.memory_limit_mb': 1024,
        'fallback.enabled': True,
        'validation.strict_mode': False
    }.get(key, default))
    
    # Initialize PDF engine
    try:
        with patch('svg_transformer.engines.pdf.canvas'):
            pdf_engine = PDFEngine(config_manager)
        print("✅ PDF Engine initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize PDF engine: {e}")
        return
    
    # Display engine information
    info = pdf_engine.get_engine_info()
    print(f"\n📋 Engine Information:")
    print(f"   - Name: {info['name']}")
    print(f"   - Version: {info['version']}")
    print(f"   - Supported formats: {', '.join(info['supported_formats'])}")
    print(f"   - Supported features: {len(info['supported_features'])} types")
    
    # Create sample SVG document
    print(f"\n📄 Creating Sample SVG Document:")
    svg_doc = create_sample_svg_document()
    print(f"   - Dimensions: {svg_doc.dimensions.width}x{svg_doc.dimensions.height} px")
    print(f"   - Elements: {svg_doc.features.element_count}")
    print(f"   - Complexity: {svg_doc.features.complexity_score:.2f}")
    print(f"   - Features: shapes, text, gradients, transforms")
    
    # Test different PDF options
    test_scenarios = [
        {
            'name': 'Standard A4 (Fit to Page)',
            'options': PDFOptions(
                page_size='A4',
                fit_to_page=True,
                preserve_vectors=True,
                embed_fonts=True
            )
        },
        {
            'name': 'Letter Size (Original Scale)',
            'options': PDFOptions(
                page_size='Letter',
                fit_to_page=False,
                preserve_vectors=True,
                margins=(36, 36, 36, 36)  # 0.5 inch margins
            )
        },
        {
            'name': 'Custom Size with Metadata',
            'options': PDFOptions(
                page_size='custom',
                fit_to_page=False,
                title='SVG Demo Document',
                author='PDF Engine',
                subject='Vector Graphics Conversion',
                keywords='SVG, PDF, Vector, Graphics'
            )
        }
    ]
    
    print(f"\n🔧 Testing PDF Conversion Scenarios:")
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n   {i}. {scenario['name']}")
        options = scenario['options']
        
        try:
            # Test page size calculation
            page_width, page_height = pdf_engine._calculate_page_size(svg_doc, options)
            print(f"      - Page size: {page_width:.1f} x {page_height:.1f} points")
            
            # Test feature support
            support_report = pdf_engine.get_feature_support_report(svg_doc)
            print(f"      - Feature support: {support_report['support_percentage']:.1f}%")
            
            # Test validation
            is_valid = pdf_engine.validate_options(options)
            print(f"      - Options valid: {'✅' if is_valid else '❌'}")
            
            # Test coordinate system setup (mock)
            mock_canvas = Mock()
            mock_canvas._pagesize = (page_width, page_height)
            scale_factor = pdf_engine._setup_coordinate_system(mock_canvas, svg_doc, options)
            print(f"      - Scale factor: {scale_factor:.3f}")
            
        except Exception as e:
            print(f"      - ❌ Error: {e}")
    
    # Test color and styling parsing
    print(f"\n🎨 Testing Color and Styling:")
    
    color_tests = [
        ('#ff0000', 'Hex Red'),
        ('rgb(0, 255, 0)', 'RGB Green'),
        ('blue', 'Named Blue'),
        ('none', 'Transparent')
    ]
    
    for color_str, description in color_tests:
        color = pdf_engine._parse_color(color_str)
        if color:
            print(f"   - {description}: RGB({color.red:.2f}, {color.green:.2f}, {color.blue:.2f})")
        else:
            print(f"   - {description}: Transparent")
    
    # Test font mapping
    print(f"\n🔤 Testing Font Mapping:")
    
    font_tests = [
        'serif', 'sans-serif', 'monospace', 'Arial', 'Times', 'Courier', 'unknown-font'
    ]
    
    for font in font_tests:
        mapped_font = pdf_engine._map_font_family(font)
        print(f"   - {font} → {mapped_font}")
    
    # Test points parsing
    print(f"\n📐 Testing Points Parsing:")
    
    points_tests = [
        '10,20 30,40 50,60',
        '10 20 30 40 50 60',
        '100,150 200,100'
    ]
    
    for points_str in points_tests:
        parsed = pdf_engine._parse_points(points_str)
        print(f"   - '{points_str}' → {len(parsed)} points")
    
    # Performance summary
    print(f"\n📊 Performance Summary:")
    metrics = pdf_engine.get_performance_metrics()
    print(f"   - Conversions performed: {metrics['conversions_performed']}")
    print(f"   - Success rate: {metrics['success_rate']:.1%}")
    print(f"   - Average processing time: {metrics['average_processing_time']:.3f}s")
    
    # Feature support analysis
    print(f"\n🔍 Feature Support Analysis:")
    support_report = pdf_engine.get_feature_support_report(svg_doc)
    
    print(f"   - Total features detected: {support_report['total_features']}")
    print(f"   - Supported features: {len(support_report['supported_features'])}")
    print(f"   - Unsupported features: {len(support_report['unsupported_features'])}")
    print(f"   - Overall support: {support_report['support_percentage']:.1f}%")
    
    if support_report['warnings']:
        print(f"   - Warnings: {len(support_report['warnings'])}")
        for warning in support_report['warnings'][:3]:  # Show first 3 warnings
            print(f"     • {warning}")
    
    # PDF-specific capabilities
    if 'pdf_specific' in support_report:
        pdf_info = support_report['pdf_specific']
        print(f"\n📄 PDF-Specific Capabilities:")
        print(f"   - Vector preservation: {'✅' if pdf_info['vector_preservation'] else '❌'}")
        print(f"   - Text searchability: {'✅' if pdf_info['text_searchability'] else '❌'}")
        print(f"   - Scalability: {'✅' if pdf_info['scalability'] else '❌'}")
        print(f"   - Print quality: {pdf_info['print_quality']}")
        print(f"   - File size efficiency: {pdf_info['file_size_efficiency']}")
    
    print(f"\n✨ PDF Engine demo completed successfully!")
    print(f"\n💡 Key Benefits:")
    print(f"   • Vector graphics preservation")
    print(f"   • Searchable text content")
    print(f"   • Scalable output quality")
    print(f"   • Professional print support")
    print(f"   • Flexible page sizing")


if __name__ == "__main__":
    demo_pdf_engine()