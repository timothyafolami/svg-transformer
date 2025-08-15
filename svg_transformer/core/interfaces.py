"""Core interfaces and abstract base classes for SVG transformation."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union
from pathlib import Path
from io import IOBase

from ..models.document import SVGDocument
from ..models.options import ConversionOptions
from ..models.results import ConversionResult, ValidationResult, FeatureSet


class ConversionEngine(ABC):
    """Abstract base class for format-specific conversion engines."""

    def __init__(self, config_manager: "ConfigManager"):
        """Initialize engine with configuration.

        Args:
            config_manager: Configuration manager instance
        """
        self.config = config_manager

    @abstractmethod
    def render(self, svg_doc: SVGDocument, options: ConversionOptions) -> bytes:
        """Render SVG document to target format.

        Args:
            svg_doc: Parsed SVG document
            options: Conversion options and parameters

        Returns:
            Rendered output as bytes

        Raises:
            ConversionError: If rendering fails
        """
        pass

    @abstractmethod
    def supports_feature(self, feature: str) -> bool:
        """Check if engine supports a specific SVG feature.

        Args:
            feature: SVG feature name

        Returns:
            True if feature is supported
        """
        pass

    @abstractmethod
    def get_supported_formats(self) -> List[str]:
        """Get list of output formats supported by this engine.

        Returns:
            List of supported format strings
        """
        pass

    def get_engine_info(self) -> Dict[str, Any]:
        """Get information about this engine.

        Returns:
            Dictionary with engine information
        """
        return {
            "name": self.__class__.__name__,
            "supported_formats": self.get_supported_formats(),
            "version": getattr(self, "VERSION", "unknown"),
        }

    def validate_options(self, options: ConversionOptions) -> bool:
        """Validate conversion options for this engine.

        Args:
            options: Options to validate

        Returns:
            True if options are valid
        """
        return True  # Default implementation accepts all options


class FeatureHandler(ABC):
    """Abstract base class for SVG feature handlers."""

    @abstractmethod
    def can_handle(self, element: Any) -> bool:
        """Check if handler can process the given SVG element.

        Args:
            element: SVG element to check

        Returns:
            True if handler can process element
        """
        pass

    @abstractmethod
    def process(self, element: Any, context: Dict[str, Any]) -> Any:
        """Process SVG element with given context.

        Args:
            element: SVG element to process
            context: Processing context and parameters

        Returns:
            Processed result
        """
        pass


class Parser(ABC):
    """Abstract base class for SVG parsers."""

    @abstractmethod
    def parse(self, svg_input: Union[str, Path, IOBase]) -> SVGDocument:
        """Parse SVG input into document model.

        Args:
            svg_input: SVG content as string, file path, or file object

        Returns:
            Parsed SVG document

        Raises:
            ParseError: If parsing fails
        """
        pass

    @abstractmethod
    def validate(self, svg_doc: SVGDocument) -> ValidationResult:
        """Validate SVG document against specifications.

        Args:
            svg_doc: SVG document to validate

        Returns:
            Validation result with errors and warnings
        """
        pass


class FeatureDetector(ABC):
    """Abstract base class for SVG feature detection."""

    @abstractmethod
    def analyze_features(self, svg_doc: SVGDocument) -> FeatureSet:
        """Analyze SVG document to detect used features.

        Args:
            svg_doc: SVG document to analyze

        Returns:
            Set of detected features and complexity metrics
        """
        pass

    @abstractmethod
    def calculate_complexity_score(self, features: FeatureSet) -> float:
        """Calculate complexity score based on detected features.

        Args:
            features: Detected feature set

        Returns:
            Complexity score (0.0 to 1.0)
        """
        pass


class ErrorHandler(ABC):
    """Abstract base class for error handling."""

    @abstractmethod
    def handle_error(self, error: Exception, context: Dict[str, Any]) -> Optional[Any]:
        """Handle error with given context.

        Args:
            error: Exception that occurred
            context: Error context information

        Returns:
            Recovery result or None if unrecoverable
        """
        pass

    @abstractmethod
    def log_warning(self, message: str, context: Dict[str, Any]) -> None:
        """Log warning message with context.

        Args:
            message: Warning message
            context: Warning context information
        """
        pass


class ConfigManager(ABC):
    """Abstract base class for configuration management."""

    @abstractmethod
    def load_config(self, config_path: Optional[Path] = None) -> Dict[str, Any]:
        """Load configuration from file or defaults.

        Args:
            config_path: Optional path to configuration file

        Returns:
            Configuration dictionary
        """
        pass

    @abstractmethod
    def get_engine_preferences(self) -> Dict[str, str]:
        """Get engine selection preferences.

        Returns:
            Dictionary mapping formats to preferred engines
        """
        pass

    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> ValidationResult:
        """Validate configuration parameters.

        Args:
            config: Configuration to validate

        Returns:
            Validation result
        """
        pass
