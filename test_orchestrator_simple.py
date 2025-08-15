#!/usr/bin/env python3
"""Simple test of the orchestrator functionality."""

from xml.etree.ElementTree import Element
from svg_transformer.core.orchestrator import ConversionOrchestrator
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.document import SVGDocument, ViewBox
from svg_transformer.models.options import PNGOptions
from svg_transformer.models.results import FeatureSet

def test_orchestrator():
    """Test basic orchestrator functionality."""
    print("🧪 Testing Conversion Orchestrator")
    
    # Create components
    config_manager = DefaultConfigManager()
    orchestrator = ConversionOrchestrator(config_manager)
    
    # Create mock SVG document
    root = Element('svg')
    root.set('width', '100')
    root.set('height', '100')
    
    doc = SVGDocument(
        root=root,
        viewbox=ViewBox(0, 0, 100, 100),
        is_parsed=True,
        is_analyzed=True,
        features=FeatureSet(
            basic_shapes=True,
            element_count=5,
            complexity_score=0.3
        )
    )
    
    print(f"✅ Created SVG document with root: {doc.root}")
    print(f"✅ Document is parsed: {doc.is_parsed}")
    print(f"✅ Root element exists: {doc.root is not None}")
    
    # Test engine registration
    from tests.test_orchestrator import MockEngine
    orchestrator.register_engine('png', 'mock', MockEngine)
    
    print(f"✅ Registered mock engine")
    print(f"✅ Available engines: {orchestrator.get_available_engines()}")
    print(f"✅ Supports PNG: {orchestrator.supports_format('png')}")
    
    # Test conversion
    try:
        options = PNGOptions(resolution=(200, 200))
        result = orchestrator.convert(doc, 'png', options)
        
        print(f"✅ Conversion successful!")
        print(f"   - Success: {result.success}")
        print(f"   - Format: {result.format}")
        print(f"   - Output size: {len(result.output_data)} bytes")
        print(f"   - Processing time: {result.processing_time:.3f}s")
        print(f"   - Engine used: {result.metadata.get('engine_used')}")
        
        # Test statistics
        stats = orchestrator.get_conversion_stats()
        print(f"✅ Statistics: {stats}")
        
    except Exception as e:
        print(f"❌ Conversion failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_orchestrator()