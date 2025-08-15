"""Tests for SVG feature detection functionality."""

import pytest
from xml.etree.ElementTree import fromstring

from svg_transformer.core.feature_detector import SVGFeatureDetector
from svg_transformer.core.parser import SVGParser
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.document import SVGDocument, ViewBox
from svg_transformer.models.results import FeatureSet
from svg_transformer.exceptions import SVGTransformerError


class TestSVGFeatureDetector:
    """Test cases for SVG feature detector."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a default configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def detector(self, config_manager):
        """Create a feature detector instance."""
        return SVGFeatureDetector(config_manager)
    
    def test_basic_shapes_detection(self, detector):
        """Test detection of basic shapes."""
        svg_with_shapes = '''<svg xmlns="http://www.w3.org/2000/svg">
            <rect x="0" y="0" width="100" height="100"/>
            <circle cx="50" cy="50" r="25"/>
            <ellipse cx="50" cy="50" rx="30" ry="20"/>
            <line x1="0" y1="0" x2="100" y2="100"/>
            <polyline points="0,0 50,50 100,0"/>
            <polygon points="0,0 50,50 100,0 50,-50"/>
            <path d="M 0 0 L 100 100 Z"/>
        </svg>'''
        
        root = fromstring(svg_with_shapes)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.basic_shapes
        assert features.element_count > 7  # svg + 7 shapes
    
    def test_text_elements_detection(self, detector):
        """Test detection of text elements."""
        svg_with_text = '''<svg xmlns="http://www.w3.org/2000/svg">
            <text x="10" y="20">Hello World</text>
            <text x="10" y="40">
                <tspan>Styled</tspan> text
            </text>
        </svg>'''
        
        root = fromstring(svg_with_text)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.text_elements
    
    def test_gradient_detection(self, detector):
        """Test detection of gradients."""
        svg_with_gradients = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="grad1">
                    <stop offset="0%" stop-color="red"/>
                    <stop offset="100%" stop-color="blue"/>
                </linearGradient>
                <radialGradient id="grad2">
                    <stop offset="0%" stop-color="white"/>
                    <stop offset="100%" stop-color="black"/>
                </radialGradient>
            </defs>
            <rect fill="url(#grad1)" width="100" height="50"/>
            <circle fill="url(#grad2)" cx="50" cy="75" r="25"/>
        </svg>'''
        
        root = fromstring(svg_with_gradients)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert len(features.gradients) >= 2
        assert 'linearGradient' in features.gradients
        assert 'radialGradient' in features.gradients
    
    def test_pattern_detection(self, detector):
        """Test detection of patterns."""
        svg_with_pattern = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <pattern id="pattern1" patternUnits="userSpaceOnUse" width="10" height="10">
                    <rect width="10" height="10" fill="yellow"/>
                    <circle cx="5" cy="5" r="2" fill="red"/>
                </pattern>
            </defs>
            <rect fill="url(#pattern1)" width="100" height="100"/>
        </svg>'''
        
        root = fromstring(svg_with_pattern)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert len(features.patterns) > 0
        assert 'pattern' in features.patterns
    
    def test_filter_detection(self, detector):
        """Test detection of filters."""
        svg_with_filters = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <filter id="blur">
                    <feGaussianBlur stdDeviation="3"/>
                </filter>
                <filter id="shadow">
                    <feDropShadow dx="2" dy="2" stdDeviation="3"/>
                </filter>
            </defs>
            <rect filter="url(#blur)" width="50" height="50"/>
            <circle filter="url(#shadow)" cx="75" cy="25" r="20"/>
        </svg>'''
        
        root = fromstring(svg_with_filters)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert len(features.filters) > 0
        assert 'feGaussianBlur' in features.filters or 'filter_reference' in features.filters
    
    def test_animation_detection(self, detector):
        """Test detection of animations."""
        svg_with_animation = '''<svg xmlns="http://www.w3.org/2000/svg">
            <rect width="50" height="50">
                <animate attributeName="x" values="0;100;0" dur="2s" repeatCount="indefinite"/>
                <animateTransform attributeName="transform" type="rotate" 
                                values="0;360" dur="1s" repeatCount="indefinite"/>
            </rect>
        </svg>'''
        
        root = fromstring(svg_with_animation)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert len(features.animations) > 0
        assert 'animate' in features.animations
        assert 'animateTransform' in features.animations
    
    def test_transform_detection(self, detector):
        """Test detection of transformations."""
        svg_with_transforms = '''<svg xmlns="http://www.w3.org/2000/svg">
            <rect transform="translate(10,20)" width="50" height="50"/>
            <circle transform="rotate(45) scale(1.5)" cx="50" cy="50" r="20"/>
            <g transform="matrix(1,0,0,1,30,40)">
                <rect width="20" height="20"/>
            </g>
        </svg>'''
        
        root = fromstring(svg_with_transforms)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.transformations
    
    def test_mask_and_clippath_detection(self, detector):
        """Test detection of masks and clipping paths."""
        svg_with_mask_clip = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <mask id="mask1">
                    <rect width="100" height="100" fill="white"/>
                    <circle cx="50" cy="50" r="25" fill="black"/>
                </mask>
                <clipPath id="clip1">
                    <circle cx="50" cy="50" r="30"/>
                </clipPath>
            </defs>
            <rect mask="url(#mask1)" width="100" height="100" fill="red"/>
            <rect clip-path="url(#clip1)" width="100" height="100" fill="blue"/>
        </svg>'''
        
        root = fromstring(svg_with_mask_clip)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.masks
        assert features.clipping_paths
    
    def test_marker_detection(self, detector):
        """Test detection of markers."""
        svg_with_markers = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" 
                        orient="auto" markerUnits="strokeWidth">
                    <path d="M0,0 L0,6 L9,3 z" fill="black"/>
                </marker>
            </defs>
            <line x1="10" y1="10" x2="90" y2="90" marker-end="url(#arrow)" stroke="black"/>
        </svg>'''
        
        root = fromstring(svg_with_markers)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.markers
    
    def test_symbol_and_use_detection(self, detector):
        """Test detection of symbols and use elements."""
        svg_with_symbols = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <symbol id="star" viewBox="0 0 10 10">
                    <path d="M5,0 L6,4 L10,4 L7,6 L8,10 L5,8 L2,10 L3,6 L0,4 L4,4 Z"/>
                </symbol>
            </defs>
            <use href="#star" x="10" y="10"/>
            <use href="#star" x="30" y="30" transform="scale(2)"/>
        </svg>'''
        
        root = fromstring(svg_with_symbols)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.symbols
        assert features.use_elements
    
    def test_script_detection(self, detector):
        """Test detection of scripts."""
        svg_with_script = '''<svg xmlns="http://www.w3.org/2000/svg">
            <script type="text/javascript">
                function changeColor() {
                    document.getElementById('rect1').setAttribute('fill', 'red');
                }
            </script>
            <rect id="rect1" width="50" height="50" onclick="changeColor()"/>
        </svg>'''
        
        root = fromstring(svg_with_script)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.scripts
    
    def test_style_analysis(self, detector):
        """Test analysis of style attributes."""
        svg_with_styles = '''<svg xmlns="http://www.w3.org/2000/svg">
            <rect style="fill: url(#grad1); filter: url(#blur); transform: rotate(45deg)" 
                  width="50" height="50"/>
            <text style="font-family: 'Custom Font', serif; font-size: 14px">Styled Text</text>
        </svg>'''
        
        root = fromstring(svg_with_styles)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.transformations
        assert features.has_custom_fonts
        assert len(features.gradients) > 0  # style_reference should be detected
        assert len(features.filters) > 0   # style_filter should be detected
    
    def test_complexity_scoring(self, detector):
        """Test complexity score calculation."""
        # Simple SVG
        simple_svg = '''<svg xmlns="http://www.w3.org/2000/svg">
            <rect width="100" height="100"/>
        </svg>'''
        
        root = fromstring(simple_svg)
        svg_doc = SVGDocument(root=root)
        simple_features = detector.analyze_features(svg_doc)
        
        # Complex SVG
        complex_svg = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="grad1">
                    <stop offset="0%" stop-color="red"/>
                    <stop offset="100%" stop-color="blue"/>
                </linearGradient>
                <filter id="blur">
                    <feGaussianBlur stdDeviation="3"/>
                    <feColorMatrix type="saturate" values="2"/>
                </filter>
                <pattern id="pattern1" width="10" height="10">
                    <rect width="10" height="10" fill="yellow"/>
                </pattern>
            </defs>
            <script>console.log('interactive');</script>
            <g transform="translate(50,50)">
                <rect filter="url(#blur)" fill="url(#grad1)" width="100" height="100">
                    <animate attributeName="opacity" values="0;1;0" dur="2s" repeatCount="indefinite"/>
                </rect>
                <circle fill="url(#pattern1)" cx="50" cy="50" r="30"/>
                <text font-family="CustomFont">Complex Text</text>
            </g>
        </svg>'''
        
        root = fromstring(complex_svg)
        svg_doc = SVGDocument(root=root)
        complex_features = detector.analyze_features(svg_doc)
        
        assert simple_features.complexity_score < complex_features.complexity_score
        assert complex_features.complexity_score > 0.3  # Should be reasonably complex
    
    def test_nesting_depth_calculation(self, detector):
        """Test calculation of nesting depth."""
        nested_svg = '''<svg xmlns="http://www.w3.org/2000/svg">
            <g>
                <g>
                    <g>
                        <rect width="50" height="50"/>
                    </g>
                </g>
            </g>
        </svg>'''
        
        root = fromstring(nested_svg)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        assert features.max_nesting_depth >= 3  # svg > g > g > g > rect
    
    def test_viewbox_detection(self, detector):
        """Test viewBox detection."""
        svg_with_viewbox = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
        </svg>'''
        
        svg_without_viewbox = '''<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">
        </svg>'''
        
        # With viewBox
        root = fromstring(svg_with_viewbox)
        svg_doc = SVGDocument(root=root, viewbox=ViewBox(0, 0, 100, 100))
        features = detector.analyze_features(svg_doc)
        assert features.has_viewbox
        
        # Without viewBox
        root = fromstring(svg_without_viewbox)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        assert not features.has_viewbox
    
    def test_empty_document_handling(self, detector):
        """Test handling of empty or invalid documents."""
        with pytest.raises(SVGTransformerError):
            svg_doc = SVGDocument(root=None)
            detector.analyze_features(svg_doc)
    
    def test_feature_recommendations(self, detector):
        """Test feature-based recommendations."""
        complex_svg = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <filter id="complex-filter">
                    <feGaussianBlur stdDeviation="3"/>
                    <feColorMatrix type="saturate" values="2"/>
                    <feOffset dx="2" dy="2"/>
                    <feBlend mode="multiply"/>
                    <feComposite operator="over"/>
                    <feMorphology operator="dilate" radius="1"/>
                </filter>
            </defs>
            <script>console.log('interactive');</script>
            <rect filter="url(#complex-filter)" width="100" height="100">
                <animate attributeName="opacity" values="0;1;0" dur="2s"/>
            </rect>
            <text font-family="CustomFont, serif">Custom Font Text</text>
        </svg>'''
        
        root = fromstring(complex_svg)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        recommendations = detector.get_feature_recommendations(features)
        
        assert 'engines' in recommendations
        assert 'preprocessing' in recommendations
        assert 'fallbacks' in recommendations
        assert 'warnings' in recommendations
        
        # Should recommend Cairo for filters
        engine_recs = ' '.join(recommendations['engines'])
        assert 'cairo' in engine_recs.lower() or 'filter' in engine_recs.lower()
        
        # Should recommend HTML engine for animations
        assert any('html' in rec.lower() or 'animation' in rec.lower() 
                  for rec in recommendations['engines'])
    
    def test_get_all_features_method(self, detector):
        """Test the get_all_features method."""
        svg_with_multiple_features = '''<svg xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="grad1">
                    <stop offset="0%" stop-color="red"/>
                </linearGradient>
                <filter id="blur">
                    <feGaussianBlur stdDeviation="3"/>
                </filter>
            </defs>
            <rect fill="url(#grad1)" filter="url(#blur)" transform="rotate(45)" width="50" height="50"/>
            <text font-family="CustomFont">Text</text>
            <script>console.log('test');</script>
        </svg>'''
        
        root = fromstring(svg_with_multiple_features)
        svg_doc = SVGDocument(root=root)
        features = detector.analyze_features(svg_doc)
        
        all_features = features.get_all_features()
        
        assert 'basic_shapes' in all_features
        assert 'text_elements' in all_features
        assert 'transformations' in all_features
        assert 'scripts' in all_features
        assert 'custom_fonts' in all_features
        assert any(f.startswith('gradient:') for f in all_features)
        assert any(f.startswith('filter:') for f in all_features)


@pytest.mark.integration
class TestFeatureDetectorIntegration:
    """Integration tests for feature detector with parser."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a default configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def parser(self, config_manager):
        """Create an SVG parser instance."""
        return SVGParser(config_manager)
    
    @pytest.fixture
    def detector(self, config_manager):
        """Create a feature detector instance."""
        return SVGFeatureDetector(config_manager)
    
    def test_parser_integration(self, parser, detector):
        """Test integration between parser and feature detector."""
        svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
        <svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
            <title>Integration Test</title>
            <defs>
                <linearGradient id="gradient1">
                    <stop offset="0%" stop-color="#ff0000"/>
                    <stop offset="100%" stop-color="#0000ff"/>
                </linearGradient>
                <filter id="shadow">
                    <feDropShadow dx="2" dy="2" stdDeviation="3"/>
                </filter>
            </defs>
            <rect x="10" y="10" width="180" height="180" 
                  fill="url(#gradient1)" filter="url(#shadow)" 
                  transform="rotate(5)"/>
            <text x="100" y="100" text-anchor="middle" font-size="16">
                Integration Test
            </text>
        </svg>'''
        
        # Parse the SVG
        doc = parser.parse(svg_content)
        
        # Analyze features
        features = detector.analyze_features(doc)
        
        # Verify integration worked
        assert doc.features is not None
        assert doc.is_analyzed
        assert features.basic_shapes
        assert features.text_elements
        assert features.transformations
        assert features.has_viewbox
        assert len(features.gradients) > 0
        assert len(features.filters) > 0
        assert features.complexity_score > 0