"""Base conversion engine implementation with common utilities."""

import time
from abc import ABC, abstractmethod
from typing import Dict, List, Set, Any, Optional, Union
from pathlib import Path

from ..core.interfaces import ConversionEngine, ConfigManager
from ..models.document import SVGDocument
from ..models.options import ConversionOptions
from ..models.results import ConversionResult
from ..exceptions import ConversionError, EngineError


class BaseConversionEngine(ConversionEngine):
    """Base implementation for conversion engines with common functionality."""
    
    VERSION = "1.0.0"
    
    # Common SVG features that most engines should support
    COMMON_SUPPORTED_FEATURES = {
        'basic_shapes', 'text_elements', 'transformations', 'gradients:linear', 
        'gradients:radial', 'basic_filters', 'clipping_paths'
    }
    
    def __init__(self, config_manager: ConfigManager):
        """Initialize base engine with configuration.
        
        Args:
            config_manager: Configuration manager instance
        """
        super().__init__(config_manager)
        self.conversion_stats = {
            'conversions_performed': 0,
            'total_processing_time': 0.0,
            'average_processing_time': 0.0,
            'errors_encountered': 0
        }
        
        # Engine-specific supported features (to be overridden by subclasses)
        self._supported_features: Set[str] = set(self.COMMON_SUPPORTED_FEATURES)
        
        # Performance settings
        self.max_processing_time = config_manager.get('performance.max_processing_time', 300)  # 5 minutes
        self.memory_limit_mb = config_manager.get('performance.memory_limit_mb', 1024)  # 1GB
        
        # Quality settings
        self.enable_fallbacks = config_manager.get('fallback.enabled', True)
        self.strict_mode = config_manager.get('validation.strict_mode', False)
    
    def render(self, svg_doc: SVGDocument, options: ConversionOptions) -> bytes:
        """Render SVG document to target format with timing and error handling.
        
        Args:
            svg_doc: Parsed SVG document
            options: Conversion options
            
        Returns:
            Rendered output as bytes
            
        Raises:
            EngineError: If rendering fails
        """
        start_time = time.time()
        
        try:
            # Pre-render validation
            self._validate_render_inputs(svg_doc, options)
            
            # Pre-render processing
            processed_doc = self._preprocess_document(svg_doc, options)
            
            # Perform actual rendering (implemented by subclasses)
            output_data = self._perform_render(processed_doc, options)
            
            # Post-render processing
            final_output = self._postprocess_output(output_data, processed_doc, options)
            
            # Update statistics
            processing_time = time.time() - start_time
            self._update_stats(processing_time, success=True)
            
            return final_output
            
        except Exception as e:
            processing_time = time.time() - start_time
            self._update_stats(processing_time, success=False)
            
            if isinstance(e, EngineError):
                raise
            else:
                raise EngineError(
                    self.__class__.__name__,
                    f"Rendering failed: {e}",
                    {
                        'processing_time': processing_time,
                        'svg_complexity': svg_doc.features.complexity_score if svg_doc.features else 0.0,
                        'element_count': svg_doc.features.element_count if svg_doc.features else 0
                    }
                )
    
    @abstractmethod
    def _perform_render(self, svg_doc: SVGDocument, options: ConversionOptions) -> bytes:
        """Perform the actual rendering (implemented by subclasses).
        
        Args:
            svg_doc: Preprocessed SVG document
            options: Conversion options
            
        Returns:
            Rendered output as bytes
        """
        pass
    
    def supports_feature(self, feature: str) -> bool:
        """Check if engine supports a specific SVG feature.
        
        Args:
            feature: SVG feature name (e.g., 'filter:feGaussianBlur', 'gradients:linear')
            
        Returns:
            True if feature is supported
        """
        # Check exact match first
        if feature in self._supported_features:
            return True
        
        # Check category matches
        if ':' not in feature:
            # Looking for category support (e.g., 'gradients', 'filters')
            # Check if we have any specific features in this category
            for supported in self._supported_features:
                if ':' in supported:
                    supported_category = supported.split(':')[0]
                    # Handle plural forms (gradients -> gradient, filters -> filter)
                    if (supported_category == feature or 
                        supported_category + 's' == feature or
                        supported_category == feature.rstrip('s')):
                        return True
                # Also check if we have the exact category name
                elif supported == feature:
                    return True
        else:
            # Looking for specific feature (e.g., 'filter:feGaussianBlur')
            # Only return True for exact matches - don't assume category support
            return feature in self._supported_features
        
        return False
    
    def get_supported_formats(self) -> List[str]:
        """Get list of output formats supported by this engine.
        
        Returns:
            List of supported format strings (to be overridden by subclasses)
        """
        return []
    
    def get_engine_info(self) -> Dict[str, Any]:
        """Get comprehensive information about this engine.
        
        Returns:
            Dictionary with engine information
        """
        return {
            'name': self.__class__.__name__,
            'version': self.VERSION,
            'supported_formats': self.get_supported_formats(),
            'supported_features': sorted(list(self._supported_features)),
            'statistics': self.conversion_stats.copy(),
            'configuration': {
                'max_processing_time': self.max_processing_time,
                'memory_limit_mb': self.memory_limit_mb,
                'enable_fallbacks': self.enable_fallbacks,
                'strict_mode': self.strict_mode
            }
        }
    
    def validate_options(self, options: ConversionOptions) -> bool:
        """Validate conversion options for this engine.
        
        Args:
            options: Options to validate
            
        Returns:
            True if options are valid
            
        Raises:
            ConversionError: If options are invalid
        """
        if not options:
            raise ConversionError("Conversion options are required")
        
        # Note: Quality validation is handled by ConversionOptions.__post_init__
        # so we don't need to check it here again
        
        if options.output_path and not isinstance(options.output_path, Path):
            raise ConversionError("Output path must be a Path object")
        
        return True
    
    def _validate_render_inputs(self, svg_doc: SVGDocument, options: ConversionOptions) -> None:
        """Validate inputs before rendering.
        
        Args:
            svg_doc: SVG document to validate
            options: Conversion options to validate
            
        Raises:
            EngineError: If inputs are invalid
        """
        if not svg_doc or svg_doc.root is None:
            raise EngineError(
                self.__class__.__name__,
                "Invalid SVG document: missing root element"
            )
        
        if not svg_doc.is_parsed:
            raise EngineError(
                self.__class__.__name__,
                "SVG document has not been parsed"
            )
        
        # Validate options
        try:
            self.validate_options(options)
        except ConversionError as e:
            raise EngineError(self.__class__.__name__, f"Invalid options: {e}")
        
        # Check for unsupported features if in strict mode
        if self.strict_mode and svg_doc.features:
            unsupported_features = self._check_unsupported_features(svg_doc.features)
            if unsupported_features:
                raise EngineError(
                    self.__class__.__name__,
                    f"Unsupported features in strict mode: {', '.join(unsupported_features)}"
                )
    
    def _preprocess_document(self, svg_doc: SVGDocument, options: ConversionOptions) -> SVGDocument:
        """Preprocess SVG document before rendering.
        
        Args:
            svg_doc: Original SVG document
            options: Conversion options
            
        Returns:
            Preprocessed SVG document
        """
        # Base implementation returns document as-is
        # Subclasses can override for format-specific preprocessing
        return svg_doc
    
    def _postprocess_output(self, output_data: bytes, svg_doc: SVGDocument, 
                          options: ConversionOptions) -> bytes:
        """Postprocess rendered output.
        
        Args:
            output_data: Raw rendered output
            svg_doc: Source SVG document
            options: Conversion options
            
        Returns:
            Final processed output
        """
        # Base implementation returns output as-is
        # Subclasses can override for format-specific postprocessing
        return output_data
    
    def _check_unsupported_features(self, features) -> List[str]:
        """Check for unsupported features in the SVG.
        
        Args:
            features: FeatureSet from SVG analysis
            
        Returns:
            List of unsupported feature names
        """
        unsupported = []
        
        # Check filters - each filter must be explicitly supported
        for filter_type in features.filters:
            feature_name = f"filter:{filter_type}"
            if not self.supports_feature(feature_name):
                unsupported.append(feature_name)
        
        # Check gradients - each gradient must be explicitly supported
        for gradient_type in features.gradients:
            feature_name = f"gradient:{gradient_type}"
            if not self.supports_feature(feature_name):
                unsupported.append(feature_name)
        
        # Check animations - each animation must be explicitly supported
        for animation_type in features.animations:
            feature_name = f"animation:{animation_type}"
            if not self.supports_feature(feature_name):
                unsupported.append(feature_name)
        
        # Check advanced features
        if features.masks and not self.supports_feature("masks"):
            unsupported.append("masks")
        
        if features.scripts and not self.supports_feature("scripts"):
            unsupported.append("scripts")
        
        if hasattr(features, 'has_blend_modes') and features.has_blend_modes:
            if not self.supports_feature("blend_modes"):
                unsupported.append("blend_modes")
        
        return unsupported
    
    def _update_stats(self, processing_time: float, success: bool) -> None:
        """Update engine statistics.
        
        Args:
            processing_time: Time taken for this conversion
            success: Whether conversion was successful
        """
        self.conversion_stats['conversions_performed'] += 1
        self.conversion_stats['total_processing_time'] += processing_time
        
        if success:
            # Update average processing time
            total_conversions = self.conversion_stats['conversions_performed']
            total_time = self.conversion_stats['total_processing_time']
            self.conversion_stats['average_processing_time'] = total_time / total_conversions
        else:
            self.conversion_stats['errors_encountered'] += 1
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for this engine.
        
        Returns:
            Dictionary with performance data
        """
        stats = self.conversion_stats
        total_conversions = stats['conversions_performed']
        
        if total_conversions == 0:
            return {
                'conversions_performed': 0,
                'success_rate': 0.0,
                'average_processing_time': 0.0,
                'total_processing_time': 0.0
            }
        
        success_rate = (total_conversions - stats['errors_encountered']) / total_conversions
        
        return {
            'conversions_performed': total_conversions,
            'success_rate': success_rate,
            'average_processing_time': stats['average_processing_time'],
            'total_processing_time': stats['total_processing_time'],
            'errors_encountered': stats['errors_encountered']
        }
    
    def reset_stats(self) -> None:
        """Reset engine statistics."""
        self.conversion_stats = {
            'conversions_performed': 0,
            'total_processing_time': 0.0,
            'average_processing_time': 0.0,
            'errors_encountered': 0
        }
    
    def add_supported_feature(self, feature: str) -> None:
        """Add a supported feature to this engine.
        
        Args:
            feature: Feature name to add
        """
        self._supported_features.add(feature)
    
    def remove_supported_feature(self, feature: str) -> None:
        """Remove a supported feature from this engine.
        
        Args:
            feature: Feature name to remove
        """
        self._supported_features.discard(feature)
    
    def get_feature_support_report(self, svg_doc: SVGDocument) -> Dict[str, Any]:
        """Generate a feature support report for a specific SVG document.
        
        Args:
            svg_doc: SVG document to analyze
            
        Returns:
            Dictionary with feature support analysis
        """
        if not svg_doc.features:
            return {
                'total_features': 0,
                'supported_features': [],
                'unsupported_features': [],
                'support_percentage': 100.0,
                'warnings': ['No feature analysis available']
            }
        
        all_features = svg_doc.features.get_all_features()
        supported = []
        unsupported = []
        
        for feature in all_features:
            if self.supports_feature(feature):
                supported.append(feature)
            else:
                unsupported.append(feature)
        
        total_features = len(all_features)
        support_percentage = (len(supported) / total_features * 100) if total_features > 0 else 100.0
        
        warnings = []
        if support_percentage < 100:
            warnings.append(f"{len(unsupported)} features may not be fully supported")
        
        if svg_doc.features.complexity_score > 0.8:
            warnings.append("High complexity document - conversion may be slow")
        
        return {
            'total_features': total_features,
            'supported_features': supported,
            'unsupported_features': unsupported,
            'support_percentage': support_percentage,
            'warnings': warnings,
            'complexity_score': svg_doc.features.complexity_score
        }