"""Tests for SVG parser functionality."""

import pytest
from pathlib import Path
from io import StringIO
from xml.etree.ElementTree import Element

from svg_transformer.core.parser import SVGParser
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.document import SVGDocument, ViewBox, Dimensions
from svg_transformer.exceptions import ParseError


class TestSVGParser:
    """Test cases for SVG parser."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a default configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def parser(self, config_manager):
        """Create an SVG parser instance."""
        return SVGParser(config_manager)
    
    @pytest.fixture
    def simple_svg(self):
        """Simple valid SVG content."""
        return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">
    <title>Test SVG</title>
    <desc>A simple test SVG</desc>
    <rect x="10" y="10" width="80" height="80" fill="blue"/>
</svg>'''
    
    @pytest.fixture
    def complex_svg(self):
        """Complex SVG with various features."""
        return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" 
     width="200px" height="150px" viewBox="0 0 200 150" version="1.1">
    <title>Complex SVG</title>
    <defs>
        <linearGradient id="grad1">
            <stop offset="0%" stop-color="red"/>
            <stop offset="100%" stop-color="blue"/>
        </linearGradient>
        <pattern id="pattern1" patternUnits="userSpaceOnUse" width="10" height="10">
            <rect width="10" height="10" fill="yellow"/>
        </pattern>
    </defs>
    <style>
        .text-style { font-family: Arial; font-size: 14px; }
        @import url('external.css');
    </style>
    <rect x="0" y="0" width="200" height="150" fill="url(#grad1)"/>
    <circle cx="100" cy="75" r="30" fill="url(#pattern1)" style="stroke: black; stroke-width: 2"/>
    <text x="100" y="75" class="text-style" text-anchor="middle">Hello World</text>
    <image x="10" y="10" width="50" height="50" href="external-image.png"/>
    <use x="150" y="100" href="#circle1"/>
</svg>'''
    
    def test_parse_simple_svg_string(self, parser, simple_svg):
        """Test parsing simple SVG from string."""
        doc = parser.parse(simple_svg)
        
        assert isinstance(doc, SVGDocument)
        assert doc.is_parsed
        assert doc.root is not None
        assert doc.root.tag.endswith('svg')
        
        # Check dimensions
        assert doc.dimensions is not None
        assert doc.dimensions.width == 100
        assert doc.dimensions.height == 100
        assert doc.dimensions.units == 'px'
        
        # Check viewBox
        assert doc.viewbox is not None
        assert doc.viewbox.x == 0
        assert doc.viewbox.y == 0
        assert doc.viewbox.width == 100
        assert doc.viewbox.height == 100
        
        # Check metadata
        assert doc.metadata is not None
        assert doc.metadata.title == "Test SVG"
        assert doc.metadata.description == "A simple test SVG"
    
    def test_parse_complex_svg(self, parser, complex_svg):
        """Test parsing complex SVG with various features."""
        doc = parser.parse(complex_svg)
        
        assert isinstance(doc, SVGDocument)
        assert doc.is_parsed
        
        # Check dimensions with units
        assert doc.dimensions is not None
        assert doc.dimensions.width == 200
        assert doc.dimensions.height == 150
        assert doc.dimensions.units == 'px'
        
        # Check external references
        assert len(doc.external_refs) > 0
        ref_types = [ref.type for ref in doc.external_refs]
        assert 'stylesheet' in ref_types
        assert 'image' in ref_types
        
        # Check styles
        assert doc.styles is not None
        assert len(doc.styles.css_rules) > 0
    
    def test_parse_from_file_object(self, parser, simple_svg):
        """Test parsing SVG from file object."""
        file_obj = StringIO(simple_svg)
        doc = parser.parse(file_obj)
        
        assert isinstance(doc, SVGDocument)
        assert doc.is_parsed
        assert doc.metadata.source_file is None  # No source file for StringIO
    
    def test_parse_invalid_xml(self, parser):
        """Test parsing invalid XML raises ParseError."""
        invalid_svg = '<svg><rect></svg>'  # Missing closing tag
        
        with pytest.raises(ParseError) as exc_info:
            parser.parse(invalid_svg)
        
        error_msg = str(exc_info.value)
        assert ("XML parsing error" in error_msg or 
                "Invalid XML syntax" in error_msg or
                "XML syntax" in error_msg)
    
    def test_parse_non_svg_xml(self, parser):
        """Test parsing non-SVG XML raises ParseError."""
        non_svg = '<?xml version="1.0"?><html><body>Not SVG</body></html>'
        
        with pytest.raises(ParseError) as exc_info:
            parser.parse(non_svg)
        
        assert "Document root is not an SVG element" in str(exc_info.value)
    
    def test_parse_missing_file(self, parser):
        """Test parsing missing file raises ParseError."""
        with pytest.raises(ParseError) as exc_info:
            parser.parse(Path("nonexistent.svg"))
        
        assert "SVG file not found" in str(exc_info.value)
    
    def test_validate_simple_svg(self, parser, simple_svg):
        """Test validation of simple SVG."""
        doc = parser.parse(simple_svg)
        result = parser.validate(doc)
        
        assert result.is_valid
        assert doc.is_validated
        assert len(result.errors) == 0
    
    def test_validate_svg_without_dimensions(self, parser):
        """Test validation warning for SVG without dimensions."""
        svg_no_dims = '''<svg xmlns="http://www.w3.org/2000/svg">
            <rect x="0" y="0" width="100" height="100"/>
        </svg>'''
        
        doc = parser.parse(svg_no_dims)
        result = parser.validate(doc)
        
        assert result.is_valid  # Still valid, just warnings
        assert len(result.warnings) > 0
        assert any("dimensions nor viewBox" in w for w in result.warnings)
    
    def test_validate_invalid_dimensions(self, parser):
        """Test validation error for invalid dimensions."""
        svg_invalid = '''<svg xmlns="http://www.w3.org/2000/svg" width="-100" height="100">
            <rect x="0" y="0" width="100" height="100"/>
        </svg>'''
        
        doc = parser.parse(svg_invalid)
        result = parser.validate(doc)
        
        assert not result.is_valid
        assert len(result.errors) > 0
        assert any("width must be positive" in e for e in result.errors)
    
    def test_extract_viewbox_valid(self, parser):
        """Test extraction of valid viewBox."""
        svg_with_viewbox = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="10 20 300 400">
        </svg>'''
        
        doc = parser.parse(svg_with_viewbox)
        
        assert doc.viewbox is not None
        assert doc.viewbox.x == 10
        assert doc.viewbox.y == 20
        assert doc.viewbox.width == 300
        assert doc.viewbox.height == 400
    
    def test_extract_viewbox_invalid(self, parser):
        """Test extraction of invalid viewBox returns None."""
        svg_invalid_viewbox = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="invalid">
        </svg>'''
        
        doc = parser.parse(svg_invalid_viewbox)
        
        assert doc.viewbox is None
    
    def test_extract_dimensions_with_units(self, parser):
        """Test extraction of dimensions with different units."""
        test_cases = [
            ('100px', '50px', 100, 50, 'px'),
            ('2in', '1.5in', 2, 1.5, 'in'),
            ('10cm', '5cm', 10, 5, 'cm'),
            ('100%', '50%', 100, 50, '%'),
        ]
        
        for width_str, height_str, exp_width, exp_height, exp_units in test_cases:
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width_str}" height="{height_str}">
            </svg>'''
            
            doc = parser.parse(svg)
            
            assert doc.dimensions is not None
            assert doc.dimensions.width == exp_width
            assert doc.dimensions.height == exp_height
            assert doc.dimensions.units == exp_units
    
    def test_extract_external_references(self, parser):
        """Test extraction of external references."""
        svg_with_refs = '''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">
            <image href="image1.png"/>
            <image xlink:href="image2.jpg"/>
            <use href="symbols.svg#symbol1"/>
            <style>
                @import url('styles.css');
                .class1 { background: url('bg.png'); }
            </style>
        </svg>'''
        
        doc = parser.parse(svg_with_refs)
        
        assert len(doc.external_refs) >= 4
        
        ref_urls = [ref.url for ref in doc.external_refs]
        assert 'image1.png' in ref_urls
        assert 'image2.jpg' in ref_urls
        assert 'symbols.svg#symbol1' in ref_urls
        assert 'styles.css' in ref_urls
    
    def test_extract_styles(self, parser):
        """Test extraction of styles."""
        svg_with_styles = '''<svg xmlns="http://www.w3.org/2000/svg">
            <style>
                .class1 { fill: red; }
                .class2 { stroke: blue; }
            </style>
            <rect id="rect1" style="fill: green; stroke-width: 2"/>
            <circle id="circle1" style="fill: yellow"/>
        </svg>'''
        
        doc = parser.parse(svg_with_styles)
        
        assert doc.styles is not None
        assert len(doc.styles.css_rules) > 0
        assert len(doc.styles.inline_styles) == 2
        assert 'rect1' in doc.styles.inline_styles
        assert 'circle1' in doc.styles.inline_styles
    
    def test_dimension_parsing_edge_cases(self, parser):
        """Test dimension parsing edge cases."""
        # Test various dimension formats
        test_cases = [
            ('100', 100.0, 'px'),
            ('100.5', 100.5, 'px'),
            ('.5', 0.5, 'px'),
            ('100px', 100.0, 'px'),
            ('50%', 50.0, '%'),
            ('2.5em', 2.5, 'em'),
            ('invalid', None, 'px'),
            ('', None, 'px'),
        ]
        
        for dim_str, expected_value, expected_units in test_cases:
            value, units = parser._parse_dimension(dim_str)
            assert value == expected_value
            assert units == expected_units
    
    def test_external_reference_detection(self, parser):
        """Test external reference detection logic."""
        # Test various URL types
        test_cases = [
            ('#internal', False),  # Internal reference
            ('data:image/png;base64,abc', False),  # Data URI
            ('image.png', True),  # Local file
            ('http://example.com/image.png', True),  # HTTP URL
            ('https://example.com/font.woff', True),  # HTTPS URL
            ('', False),  # Empty string
        ]
        
        for href, expected in test_cases:
            result = parser._is_external_reference(href)
            assert result == expected
    
    def test_reference_type_determination(self, parser):
        """Test reference type determination."""
        from xml.etree.ElementTree import Element
        
        test_cases = [
            ('image', 'test.png', 'image'),
            ('use', 'symbols.svg#sym1', 'symbol'),
            ('link', 'font.woff', 'font'),
            ('link', 'styles.css', 'stylesheet'),
            ('script', 'script.js', 'script'),
            ('rect', 'unknown.xyz', 'unknown'),
        ]
        
        for tag, href, expected_type in test_cases:
            elem = Element(tag)
            result = parser._determine_reference_type(elem, href)
            assert result == expected_type


@pytest.mark.integration
class TestSVGParserIntegration:
    """Integration tests for SVG parser with real files."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a default configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def parser(self, config_manager):
        """Create an SVG parser instance."""
        return SVGParser(config_manager)
    
    def test_parse_real_svg_files(self, parser, tmp_path):
        """Test parsing real SVG files if available."""
        # Create a test SVG file
        test_svg = tmp_path / "test.svg"
        test_svg.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
    <title>Integration Test SVG</title>
    <defs>
        <linearGradient id="gradient1" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#ff0000"/>
            <stop offset="50%" stop-color="#00ff00"/>
            <stop offset="100%" stop-color="#0000ff"/>
        </linearGradient>
    </defs>
    <rect x="10" y="10" width="180" height="180" fill="url(#gradient1)" stroke="black" stroke-width="2"/>
    <circle cx="100" cy="100" r="50" fill="rgba(255,255,255,0.5)"/>
    <text x="100" y="105" text-anchor="middle" font-family="Arial" font-size="16">Test</text>
</svg>''')
        
        # Parse the file
        doc = parser.parse(test_svg)
        
        assert doc.is_parsed
        assert doc.metadata.source_file == test_svg
        assert doc.metadata.file_size > 0
        assert doc.metadata.parse_time > 0
        
        # Validate the document
        result = parser.validate(doc)
        assert result.is_valid or len(result.errors) == 0  # Should be valid or have only warnings