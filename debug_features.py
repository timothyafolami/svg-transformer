#!/usr/bin/env python3
"""Debug feature support logic."""

from svg_transformer.engines.base import BaseConversionEngine
from svg_transformer.utils.config import DefaultConfigManager

class TestEngine(BaseConversionEngine):
    def __init__(self, config_manager):
        super().__init__(config_manager)
        # Add some test-specific supported features
        self._supported_features.update({
            'filter:feGaussianBlur', 'gradient:linearGradient', 'animation:animate'
        })
    
    def _perform_render(self, svg_doc, options):
        return b"test"
    
    def get_supported_formats(self):
        return ['test']

def test_feature_support():
    config = DefaultConfigManager()
    engine = TestEngine(config)
    
    print("Supported features:", sorted(engine._supported_features))
    print()
    
    # Test cases
    test_cases = [
        'basic_shapes',
        'filter:feGaussianBlur',
        'filter:feUnsupported', 
        'gradient:linearGradient',
        'gradient:radialGradient',
        'gradients',
        'filters',
        'masks'
    ]
    
    for feature in test_cases:
        supported = engine.supports_feature(feature)
        print(f"supports_feature('{feature}'): {supported}")

if __name__ == "__main__":
    test_feature_support()