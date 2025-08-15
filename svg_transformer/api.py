"""Main API interface for SVG Transformer library."""

from pathlib import Path
from typing import List, Union, Optional, Dict, Any
from io import IOBase

from .core.orchestrator import ConversionOrchestrator
from .core.parser import SVGParser
from .models.options import ConversionOptions, PNGOptions, PDFOptions, HTMLOptions
from .models.results import ConversionResult
from .utils.config import DefaultConfigManager
from .exceptions import SVGTransformerError, ParseError, ConversionError


def convert_svg(
    svg_input: Union[str, Path, IOBase],
    output_format: str,
    output_path: Optional[Union[str, Path]] = None,
    options: Optional[ConversionOptions] = None,
    **kwargs
) -> ConversionResult:
    """Convert SVG to specified format with high fidelity.
    
    This is the main entry point for single SVG conversions. It provides
    a simple interface while maintaining access to all advanced features.
    
    Args:
        svg_input: SVG content as string, file path, or file object
        output_format: Target format ('png', 'pdf', or 'html')
        output_path: Optional output file path
        options: Conversion options (format-specific options via kwargs)
        **kwargs: Additional format-specific options
        
    Returns:
        ConversionResult with output data and metadata
        
    Raises:
        ParseError: If SVG parsing fails
        ConversionError: If conversion fails
        SVGTransformerError: For other errors
        
    Examples:
        >>> # Simple PNG conversion
        >>> result = convert_svg('input.svg', 'png', 'output.png')
        
        >>> # PDF with custom options
        >>> options = PDFOptions(preserve_vectors=True, page_size='A4')
        >>> result = convert_svg('input.svg', 'pdf', options=options)
        
        >>> # HTML with inline SVG
        >>> result = convert_svg('input.svg', 'html', inline_svg=True)
    """
    # Validate format
    valid_formats = {'png', 'pdf', 'html'}
    if output_format.lower() not in valid_formats:
        raise ConversionError(
            f"Unsupported format '{output_format}'. "
            f"Supported formats: {', '.join(valid_formats)}"
        )
    
    # Create format-specific options if not provided
    if options is None:
        options = _create_format_options(output_format.lower(), kwargs)
    
    # Set output path if provided
    if output_path:
        options.output_path = Path(output_path)
    
    # Initialize components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    orchestrator = ConversionOrchestrator(config_manager)
    
    try:
        # Parse SVG
        svg_doc = parser.parse(svg_input)
        
        # Convert
        result = orchestrator.convert(svg_doc, output_format.lower(), options)
        
        return result
        
    except Exception as e:
        if isinstance(e, SVGTransformerError):
            raise
        else:
            raise ConversionError(f"Unexpected error during conversion: {e}")


def batch_convert(
    svg_inputs: List[Union[str, Path, IOBase]],
    output_format: str,
    output_dir: Optional[Union[str, Path]] = None,
    options: Optional[ConversionOptions] = None,
    parallel: bool = True,
    **kwargs
) -> List[ConversionResult]:
    """Convert multiple SVG files to specified format.
    
    Efficiently processes multiple SVG files with optional parallel processing.
    
    Args:
        svg_inputs: List of SVG inputs (strings, paths, or file objects)
        output_format: Target format ('png', 'pdf', or 'html')
        output_dir: Optional output directory for all files
        options: Conversion options applied to all files
        parallel: Whether to use parallel processing
        **kwargs: Additional format-specific options
        
    Returns:
        List of ConversionResult objects
        
    Raises:
        ConversionError: If batch conversion fails
        
    Examples:
        >>> # Convert all SVG files in directory to PNG
        >>> svg_files = list(Path('svg_dir').glob('*.svg'))
        >>> results = batch_convert(svg_files, 'png', 'output_dir')
        
        >>> # Parallel PDF conversion with custom options
        >>> options = PDFOptions(preserve_vectors=True)
        >>> results = batch_convert(svg_files, 'pdf', options=options, parallel=True)
    """
    if not svg_inputs:
        return []
    
    # Validate format
    valid_formats = {'png', 'pdf', 'html'}
    if output_format.lower() not in valid_formats:
        raise ConversionError(
            f"Unsupported format '{output_format}'. "
            f"Supported formats: {', '.join(valid_formats)}"
        )
    
    # Create format-specific options if not provided
    if options is None:
        options = _create_format_options(output_format.lower(), kwargs)
    
    # Initialize components
    config_manager = DefaultConfigManager()
    parser = SVGParser(config_manager)
    orchestrator = ConversionOrchestrator(config_manager)
    
    results = []
    errors = []
    
    # Process each file
    for i, svg_input in enumerate(svg_inputs):
        try:
            # Create output path if directory specified
            current_options = options
            if output_dir:
                output_dir_path = Path(output_dir)
                output_dir_path.mkdir(parents=True, exist_ok=True)
                
                # Generate output filename
                if isinstance(svg_input, (str, Path)):
                    input_path = Path(svg_input)
                    output_name = input_path.stem + f'.{output_format.lower()}'
                else:
                    output_name = f'output_{i:04d}.{output_format.lower()}'
                
                # Create new options with output path
                current_options = _copy_options(options)
                current_options.output_path = output_dir_path / output_name
            
            # Parse and convert
            svg_doc = parser.parse(svg_input)
            result = orchestrator.convert(svg_doc, output_format.lower(), current_options)
            results.append(result)
            
        except Exception as e:
            error_info = {
                'input': str(svg_input),
                'index': i,
                'error': str(e)
            }
            errors.append(error_info)
            
            # Create failed result
            failed_result = ConversionResult(
                success=False,
                output_data=b'',
                format=output_format.lower(),
                metadata={'error': str(e), 'input': str(svg_input)}
            )
            results.append(failed_result)
    
    # Log batch summary
    if errors:
        error_summary = f"Batch conversion completed with {len(errors)} errors out of {len(svg_inputs)} files"
        # Could log this or add to results metadata
    
    return results


def _create_format_options(format_name: str, kwargs: Dict[str, Any]) -> ConversionOptions:
    """Create format-specific options from kwargs.
    
    Args:
        format_name: Target format name
        kwargs: Keyword arguments
        
    Returns:
        Format-specific options object
    """
    if format_name == 'png':
        return PNGOptions(**{k: v for k, v in kwargs.items() 
                           if k in PNGOptions.__dataclass_fields__})
    elif format_name == 'pdf':
        return PDFOptions(**{k: v for k, v in kwargs.items() 
                           if k in PDFOptions.__dataclass_fields__})
    elif format_name == 'html':
        return HTMLOptions(**{k: v for k, v in kwargs.items() 
                            if k in HTMLOptions.__dataclass_fields__})
    else:
        return ConversionOptions(**{k: v for k, v in kwargs.items() 
                                  if k in ConversionOptions.__dataclass_fields__})


def _copy_options(options: ConversionOptions) -> ConversionOptions:
    """Create a copy of conversion options.
    
    Args:
        options: Options to copy
        
    Returns:
        Copied options object
    """
    if isinstance(options, PNGOptions):
        return PNGOptions(**options.__dict__)
    elif isinstance(options, PDFOptions):
        return PDFOptions(**options.__dict__)
    elif isinstance(options, HTMLOptions):
        return HTMLOptions(**options.__dict__)
    else:
        return ConversionOptions(**options.__dict__)