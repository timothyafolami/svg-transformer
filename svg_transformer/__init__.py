"""
SVG Transformer Library

A comprehensive Python library for high-fidelity conversion of SVG files 
to PNG, PDF, and HTML formats with 100% accuracy preservation.
"""

from .api import convert_svg, batch_convert
from .core.orchestrator import ConversionOrchestrator
from .core.parser import SVGParser
from .models.document import SVGDocument
from .models.options import ConversionOptions, PNGOptions, PDFOptions, HTMLOptions
from .exceptions import SVGTransformerError, ParseError, ConversionError

__version__ = "0.1.0"
__author__ = "SVG Transformer Team"
__email__ = "contact@svgtransformer.dev"

__all__ = [
    "convert_svg",
    "batch_convert", 
    "ConversionOrchestrator",
    "SVGParser",
    "SVGDocument",
    "ConversionOptions",
    "PNGOptions", 
    "PDFOptions",
    "HTMLOptions",
    "SVGTransformerError",
    "ParseError",
    "ConversionError",
]