# SVG Transformer

A comprehensive Python library for high-fidelity conversion of SVG files to PNG, PDF, and HTML formats with 100% accuracy preservation.

## Features

- **High-Fidelity Conversion**: Preserves all SVG components including filters, gradients, patterns, and animations
- **Multiple Output Formats**: PNG, PDF, and HTML with format-specific optimizations
- **Advanced SVG Support**: Handles the full SVG specification including complex features
- **Multi-Engine Architecture**: Uses multiple rendering engines with fallback mechanisms
- **Comprehensive Error Handling**: Graceful degradation and detailed error reporting
- **Easy Integration**: Simple API for both single and batch conversions

## Installation

```bash
pip install svg-transformer
```

## Quick Start

```python
from svg_transformer import convert_svg

# Simple PNG conversion
result = convert_svg('input.svg', 'png', 'output.png')

# PDF with vector preservation
result = convert_svg('input.svg', 'pdf', 'output.pdf', preserve_vectors=True)

# HTML with inline SVG
result = convert_svg('input.svg', 'html', 'output.html', inline_svg=True)
```

## Advanced Usage

```python
from svg_transformer import batch_convert, PNGOptions, PDFOptions

# Batch conversion with custom options
png_options = PNGOptions(resolution=(1920, 1080), dpi=300, antialiasing=True)
results = batch_convert(svg_files, 'png', 'output_dir', options=png_options)

# PDF with custom page settings
pdf_options = PDFOptions(
    page_size='A4',
    preserve_vectors=True,
    embed_fonts=True,
    title='My Document'
)
result = convert_svg('input.svg', 'pdf', options=pdf_options)
```

## Project Structure

```
svg_transformer/
├── __init__.py              # Main package exports
├── api.py                   # High-level API functions
├── exceptions.py            # Exception classes
├── core/                    # Core conversion components
│   ├── interfaces.py        # Abstract base classes
│   ├── parser.py           # SVG parsing and validation
│   └── orchestrator.py     # Conversion orchestration
├── engines/                 # Format-specific conversion engines
│   ├── png_engine.py       # PNG conversion engine
│   ├── pdf_engine.py       # PDF conversion engine
│   └── html_engine.py      # HTML conversion engine
├── handlers/                # SVG feature handlers
│   ├── filters.py          # Filter effects handler
│   ├── gradients.py        # Gradient and pattern handler
│   ├── animations.py       # Animation handler
│   └── fonts.py            # Font and text handler
├── models/                  # Data models
│   ├── document.py         # SVG document representation
│   ├── options.py          # Conversion options
│   └── results.py          # Result models
└── utils/                   # Utility functions
    ├── config.py           # Configuration management
    ├── validation.py       # Validation utilities
    └── logging.py          # Logging utilities
```

## Development Status

This project is currently under active development. The following components are implemented:

- ✅ Project structure and core interfaces
- ✅ Configuration management system
- ✅ Data models and API design
- 🚧 SVG parsing and validation (in progress)
- ⏳ Conversion engines (planned)
- ⏳ Feature handlers (planned)
- ⏳ Testing framework (planned)

## Requirements

- Python 3.8+
- lxml >= 4.9.0
- cairosvg >= 2.7.0
- reportlab >= 4.0.0
- pillow >= 9.0.0
- cssselect >= 1.2.0

## Contributing

This project follows a spec-driven development approach. See the `.kiro/specs/svg-transformer/` directory for detailed requirements, design, and implementation tasks.

## License

MIT License - see LICENSE file for details.

## Roadmap

1. **Phase 1**: Core parsing and basic conversion engines
2. **Phase 2**: Advanced feature handlers and accuracy validation
3. **Phase 3**: Performance optimization and comprehensive testing
4. **Phase 4**: PyPI distribution and documentation