"""Conversion orchestrator implementation."""

import time
from typing import Dict, List, Optional, Type, Any
from pathlib import Path

from .interfaces import ConfigManager, ConversionEngine
from .feature_detector import SVGFeatureDetector
from .reference_resolver import ExternalReferenceResolver
from ..models.document import SVGDocument
from ..models.options import ConversionOptions, PNGOptions, PDFOptions, HTMLOptions
from ..models.results import ConversionResult, FeatureSet
from ..exceptions import ConversionError, EngineError


class ConversionOrchestrator:
    """Orchestrates SVG conversion across multiple engines with intelligent routing."""
    
    def __init__(self, config_manager: ConfigManager):
        """Initialize orchestrator with configuration.
        
        Args:
            config_manager: Configuration manager instance
        """
        self.config = config_manager
        self.feature_detector = SVGFeatureDetector(config_manager)
        self.reference_resolver = ExternalReferenceResolver(config_manager)
        
        # Engine registry - will be populated as engines are implemented
        self._engines: Dict[str, Dict[str, Type[ConversionEngine]]] = {
            'png': {},
            'pdf': {},
            'html': {}
        }
        
        # Conversion statistics
        self._conversion_stats = {
            'total_conversions': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'average_time': 0.0
        }
    
    def register_engine(self, format_name: str, engine_name: str, engine_class: Type[ConversionEngine]) -> None:
        """Register a conversion engine for a specific format.
        
        Args:
            format_name: Output format ('png', 'pdf', 'html')
            engine_name: Name of the engine ('cairo', 'reportlab', etc.)
            engine_class: Engine class to register
        """
        if format_name not in self._engines:
            self._engines[format_name] = {}
        
        self._engines[format_name][engine_name] = engine_class
    
    def convert(self, svg_doc: SVGDocument, output_format: str, options: ConversionOptions) -> ConversionResult:
        """Convert SVG document to specified format.
        
        Args:
            svg_doc: Parsed SVG document
            output_format: Target format ('png', 'pdf', 'html')
            options: Conversion options
            
        Returns:
            Conversion result
            
        Raises:
            ConversionError: If conversion fails
        """
        start_time = time.time()
        self._conversion_stats['total_conversions'] += 1
        
        try:
            # Validate inputs
            self._validate_conversion_inputs(svg_doc, output_format, options)
            
            # Analyze features if not already done
            if not svg_doc.is_analyzed:
                features = self.feature_detector.analyze_features(svg_doc)
            else:
                features = svg_doc.features
            
            # Resolve external references if needed
            if svg_doc.external_refs and not all(ref.resolved for ref in svg_doc.external_refs):
                base_path = svg_doc.metadata.source_file if svg_doc.metadata else None
                resolved_refs = self.reference_resolver.resolve_references(
                    svg_doc.external_refs, base_path
                )
                svg_doc.external_refs = resolved_refs
            
            # Select optimal engine
            engine = self._select_engine(features, output_format, options)
            
            # Preprocess document if needed
            preprocessed_doc = self._preprocess_document(svg_doc, features, output_format)
            
            # Perform conversion
            output_data = engine.render(preprocessed_doc, options)
            
            # Create result
            processing_time = time.time() - start_time
            result = ConversionResult(
                success=True,
                output_data=output_data,
                format=output_format,
                output_path=options.output_path,
                processing_time=processing_time,
                metadata={
                    'engine_used': engine.__class__.__name__,
                    'features_detected': len(features.get_all_features()) if features else 0,
                    'complexity_score': features.complexity_score if features else 0.0,
                    'external_refs_resolved': len([r for r in svg_doc.external_refs if r.resolved])
                }
            )
            
            # Analyze conversion quality
            self._analyze_conversion_quality(result, features, engine)
            
            # Save to file if path specified
            if options.output_path:
                result.save_to_file()
            
            # Update statistics
            self._conversion_stats['successful_conversions'] += 1
            self._update_average_time(processing_time)
            
            return result
            
        except Exception as e:
            self._conversion_stats['failed_conversions'] += 1
            
            if isinstance(e, (ConversionError, EngineError)):
                raise
            else:
                raise ConversionError(
                    f"Unexpected error during {output_format} conversion: {e}",
                    {
                        'format': output_format,
                        'engine_attempted': getattr(engine, '__class__.__name__', 'unknown') if 'engine' in locals() else 'none',
                        'processing_time': time.time() - start_time
                    }
                )
    
    def _validate_conversion_inputs(self, svg_doc: SVGDocument, output_format: str, 
                                  options: ConversionOptions) -> None:
        """Validate conversion inputs.
        
        Args:
            svg_doc: SVG document to validate
            output_format: Target format
            options: Conversion options
            
        Raises:
            ConversionError: If inputs are invalid
        """
        if not svg_doc or svg_doc.root is None:
            raise ConversionError("Invalid SVG document: missing root element")
        
        if not svg_doc.is_parsed:
            raise ConversionError("SVG document has not been parsed")
        
        valid_formats = {'png', 'pdf', 'html'}
        if output_format not in valid_formats:
            raise ConversionError(
                f"Unsupported output format: {output_format}. "
                f"Supported formats: {', '.join(valid_formats)}"
            )
        
        if not options:
            raise ConversionError("Conversion options are required")
        
        # Validate format-specific options
        if output_format == 'png' and not isinstance(options, PNGOptions):
            raise ConversionError("PNG conversion requires PNGOptions")
        elif output_format == 'pdf' and not isinstance(options, PDFOptions):
            raise ConversionError("PDF conversion requires PDFOptions")
        elif output_format == 'html' and not isinstance(options, HTMLOptions):
            raise ConversionError("HTML conversion requires HTMLOptions")
    
    def _select_engine(self, features: FeatureSet, output_format: str, 
                      options: ConversionOptions) -> ConversionEngine:
        """Select the optimal conversion engine based on features and options.
        
        Args:
            features: Detected SVG features
            output_format: Target format
            options: Conversion options
            
        Returns:
            Selected conversion engine instance
            
        Raises:
            ConversionError: If no suitable engine is available
        """
        available_engines = self._engines.get(output_format, {})
        
        if not available_engines:
            raise ConversionError(f"No engines available for {output_format} format")
        
        # Get engine preferences from config
        engine_preferences = self.config.get_engine_preferences()
        preferred_engine = engine_preferences.get(output_format)
        
        # Select engine based on features and preferences
        selected_engine_name = self._choose_engine_by_features(
            features, output_format, available_engines, preferred_engine
        )
        
        if selected_engine_name not in available_engines:
            # Fallback to first available engine
            selected_engine_name = next(iter(available_engines.keys()))
        
        # Instantiate engine
        engine_class = available_engines[selected_engine_name]
        try:
            engine = engine_class(self.config)
            return engine
        except Exception as e:
            raise ConversionError(
                f"Failed to initialize {selected_engine_name} engine: {e}",
                {'engine': selected_engine_name, 'format': output_format}
            )
    
    def _choose_engine_by_features(self, features: FeatureSet, output_format: str,
                                 available_engines: Dict[str, Type[ConversionEngine]],
                                 preferred_engine: Optional[str] = None) -> str:
        """Choose engine based on detected features.
        
        Args:
            features: Detected SVG features
            output_format: Target format
            available_engines: Available engines for format
            preferred_engine: User's preferred engine
            
        Returns:
            Selected engine name
        """
        # If user has a preference and it's available, use it
        if preferred_engine and preferred_engine in available_engines:
            return preferred_engine
        
        # Feature-based engine selection
        if output_format == 'png':
            # For PNG, prefer Cairo for complex features
            if (len(features.filters) > 0 or features.has_blend_modes or 
                features.complexity_score > 0.7):
                if 'cairo' in available_engines:
                    return 'cairo'
            
            # Default to first available
            return next(iter(available_engines.keys()))
        
        elif output_format == 'pdf':
            # For PDF, prefer ReportLab for vector preservation
            if features.text_elements and 'reportlab' in available_engines:
                return 'reportlab'
            
            # For complex graphics, prefer Cairo
            if (len(features.filters) > 0 or len(features.gradients) > 2):
                if 'cairo' in available_engines:
                    return 'cairo'
            
            return next(iter(available_engines.keys()))
        
        elif output_format == 'html':
            # For HTML, animations require special handling
            if len(features.animations) > 0 and 'custom' in available_engines:
                return 'custom'
            
            return next(iter(available_engines.keys()))
        
        # Default fallback
        return next(iter(available_engines.keys()))
    
    def _preprocess_document(self, svg_doc: SVGDocument, features: FeatureSet, 
                           output_format: str) -> SVGDocument:
        """Preprocess document for conversion.
        
        Args:
            svg_doc: Original SVG document
            features: Detected features
            output_format: Target format
            
        Returns:
            Preprocessed SVG document
        """
        # For now, return the original document
        # In the future, this could handle:
        # - Symbol inlining for use elements
        # - Path simplification for performance
        # - Filter fallback generation
        # - Font subsetting
        
        return svg_doc
    
    def _analyze_conversion_quality(self, result: ConversionResult, features: FeatureSet,
                                  engine: ConversionEngine) -> None:
        """Analyze conversion quality and add warnings.
        
        Args:
            result: Conversion result to analyze
            features: Original features
            engine: Engine used for conversion
        """
        if not features:
            return
        
        # Check for potentially problematic features
        if len(features.filters) > 0:
            unsupported_filters = []
            for filter_type in features.filters:
                if not engine.supports_feature(f"filter:{filter_type}"):
                    unsupported_filters.append(filter_type)
            
            if unsupported_filters:
                result.add_warning(
                    f"Some filters may not be fully supported: {', '.join(unsupported_filters)}"
                )
                result.features_degraded.extend(unsupported_filters)
            else:
                result.features_preserved.extend(features.filters)
        
        # Check for blend modes
        if features.has_blend_modes:
            if not engine.supports_feature("blend_modes"):
                result.add_warning("CSS blend modes may not be preserved in output")
                result.features_lost.append("blend_modes")
            else:
                result.features_preserved.append("blend_modes")
        
        # Check for animations
        if len(features.animations) > 0:
            if result.format != 'html':
                result.add_warning("Animations will be lost in static output format")
                result.features_lost.extend(features.animations)
            else:
                result.features_preserved.extend(features.animations)
        
        # Check for complex paths
        if hasattr(features, 'complex_paths') and features.complex_paths > 100:
            result.add_warning(
                f"Document contains {features.complex_paths} complex paths - "
                "conversion may be slow or memory-intensive"
            )
        
        # Check for embedded images
        if hasattr(features, 'embedded_images') and len(features.embedded_images) > 0:
            result.add_warning(
                f"Document contains {len(features.embedded_images)} embedded images - "
                "ensure proper image handling in target format"
            )
    
    def _update_average_time(self, processing_time: float) -> None:
        """Update average processing time statistics.
        
        Args:
            processing_time: Time taken for this conversion
        """
        total = self._conversion_stats['successful_conversions']
        current_avg = self._conversion_stats['average_time']
        
        # Calculate new average
        new_avg = ((current_avg * (total - 1)) + processing_time) / total
        self._conversion_stats['average_time'] = new_avg
    
    def get_conversion_stats(self) -> Dict[str, Any]:
        """Get conversion statistics.
        
        Returns:
            Dictionary with conversion statistics
        """
        return self._conversion_stats.copy()
    
    def get_available_engines(self) -> Dict[str, List[str]]:
        """Get list of available engines by format.
        
        Returns:
            Dictionary mapping formats to available engine names
        """
        return {
            format_name: list(engines.keys())
            for format_name, engines in self._engines.items()
        }
    
    def supports_format(self, output_format: str) -> bool:
        """Check if a format is supported.
        
        Args:
            output_format: Format to check
            
        Returns:
            True if format is supported
        """
        return output_format in self._engines and len(self._engines[output_format]) > 0
    
    def clear_stats(self) -> None:
        """Clear conversion statistics."""
        self._conversion_stats = {
            'total_conversions': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'average_time': 0.0
        }