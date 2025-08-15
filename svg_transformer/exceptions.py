"""Exception classes for SVG Transformer library."""


class SVGTransformerError(Exception):
    """Base exception class for SVG Transformer library."""
    
    def __init__(self, message: str, context: dict = None):
        super().__init__(message)
        self.message = message
        self.context = context or {}


class ParseError(SVGTransformerError):
    """Exception raised when SVG parsing fails."""
    pass


class ValidationError(SVGTransformerError):
    """Exception raised when SVG validation fails."""
    pass


class ConversionError(SVGTransformerError):
    """Exception raised when SVG conversion fails."""
    pass


class FeatureNotSupportedError(SVGTransformerError):
    """Exception raised when an SVG feature is not supported."""
    
    def __init__(self, feature: str, message: str = None, context: dict = None):
        self.feature = feature
        if message is None:
            message = f"SVG feature '{feature}' is not supported"
        super().__init__(message, context)


class ConfigurationError(SVGTransformerError):
    """Exception raised when configuration is invalid."""
    pass


class EngineError(SVGTransformerError):
    """Exception raised when a conversion engine fails."""
    
    def __init__(self, engine_name: str, message: str, context: dict = None):
        self.engine_name = engine_name
        super().__init__(f"Engine '{engine_name}': {message}", context)


class ExternalReferenceError(SVGTransformerError):
    """Exception raised when external references cannot be resolved."""
    
    def __init__(self, reference: str, message: str = None, context: dict = None):
        self.reference = reference
        if message is None:
            message = f"Cannot resolve external reference: {reference}"
        super().__init__(message, context)


class FilterError(SVGTransformerError):
    """Exception raised when filter processing fails."""
    
    def __init__(self, filter_type: str, message: str = None, context: dict = None):
        self.filter_type = filter_type
        if message is None:
            message = f"Filter processing failed for '{filter_type}'"
        super().__init__(message, context)