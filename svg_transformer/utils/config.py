"""Configuration management for SVG Transformer."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from ..core.interfaces import ConfigManager
from ..exceptions import ConfigurationError
from ..models.results import ValidationResult


class DefaultConfigManager(ConfigManager):
    """Default implementation of configuration manager."""
    
    DEFAULT_CONFIG = {
        "engines": {
            "png": "cairo",
            "pdf": "reportlab", 
            "html": "custom"
        },
        "quality": {
            "png_resolution": (300, 300),
            "pdf_preserve_vectors": True,
            "html_inline_svg": True
        },
        "fallback": {
            "enabled": True,
            "graceful_degradation": True,
            "log_warnings": True
        },
        "logging": {
            "level": "INFO",
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "file": None
        },
        "paths": {
            "temp_dir": None,
            "font_dirs": [],
            "cache_dir": None
        },
        "validation": {
            "strict_mode": False,
            "check_external_refs": True,
            "validate_output": True
        }
    }
    
    def __init__(self, config_path: Optional[Path] = None):
        """Initialize configuration manager.
        
        Args:
            config_path: Optional path to configuration file
        """
        self._config = self.DEFAULT_CONFIG.copy()
        self._config_path = config_path
        
        if config_path and config_path.exists():
            self._load_from_file(config_path)
        
        # Load from environment variables
        self._load_from_env()
    
    def load_config(self, config_path: Optional[Path] = None) -> Dict[str, Any]:
        """Load configuration from file or defaults.
        
        Args:
            config_path: Optional path to configuration file
            
        Returns:
            Configuration dictionary
        """
        if config_path:
            self._config_path = config_path
            if config_path.exists():
                self._load_from_file(config_path)
        
        return self._config.copy()
    
    def get_engine_preferences(self) -> Dict[str, str]:
        """Get engine selection preferences.
        
        Returns:
            Dictionary mapping formats to preferred engines
        """
        return self._config.get("engines", {}).copy()
    
    def validate_config(self, config: Dict[str, Any]) -> ValidationResult:
        """Validate configuration parameters.
        
        Args:
            config: Configuration to validate
            
        Returns:
            Validation result
        """
        errors = []
        warnings = []
        
        # Validate engine preferences
        engines = config.get("engines", {})
        valid_formats = {"png", "pdf", "html"}
        valid_engines = {
            "png": {"cairo", "custom"},
            "pdf": {"reportlab", "cairo", "custom"},
            "html": {"custom"}
        }
        
        for format_name, engine_name in engines.items():
            if format_name not in valid_formats:
                errors.append(f"Invalid format: {format_name}")
            elif engine_name not in valid_engines.get(format_name, set()):
                errors.append(f"Invalid engine '{engine_name}' for format '{format_name}'")
        
        # Validate quality settings
        quality = config.get("quality", {})
        if "png_resolution" in quality:
            resolution = quality["png_resolution"]
            if not isinstance(resolution, (list, tuple)) or len(resolution) != 2:
                errors.append("png_resolution must be a tuple of (width, height)")
            elif not all(isinstance(x, int) and x > 0 for x in resolution):
                errors.append("png_resolution values must be positive integers")
        
        # Validate paths
        paths = config.get("paths", {})
        for path_key in ["temp_dir", "cache_dir"]:
            if path_key in paths and paths[path_key]:
                path_value = Path(paths[path_key])
                if not path_value.parent.exists():
                    warnings.append(f"{path_key} parent directory does not exist: {path_value.parent}")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key.
        
        Args:
            key: Configuration key (supports dot notation)
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split(".")
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value by key.
        
        Args:
            key: Configuration key (supports dot notation)
            value: Value to set
        """
        keys = key.split(".")
        config = self._config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def save(self, config_path: Optional[Path] = None) -> None:
        """Save configuration to file.
        
        Args:
            config_path: Optional path to save configuration
            
        Raises:
            ConfigurationError: If save fails
        """
        path = config_path or self._config_path
        if not path:
            raise ConfigurationError("No configuration file path specified")
        
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w') as f:
                json.dump(self._config, f, indent=2)
        except Exception as e:
            raise ConfigurationError(f"Failed to save configuration: {e}")
    
    def _load_from_file(self, config_path: Path) -> None:
        """Load configuration from JSON file.
        
        Args:
            config_path: Path to configuration file
            
        Raises:
            ConfigurationError: If loading fails
        """
        try:
            with open(config_path, 'r') as f:
                file_config = json.load(f)
            
            # Deep merge with default config
            self._deep_merge(self._config, file_config)
            
        except json.JSONDecodeError as e:
            raise ConfigurationError(f"Invalid JSON in config file: {e}")
        except Exception as e:
            raise ConfigurationError(f"Failed to load config file: {e}")
    
    def _load_from_env(self) -> None:
        """Load configuration from environment variables."""
        env_mappings = {
            "SVG_TRANSFORMER_PNG_ENGINE": "engines.png",
            "SVG_TRANSFORMER_PDF_ENGINE": "engines.pdf", 
            "SVG_TRANSFORMER_HTML_ENGINE": "engines.html",
            "SVG_TRANSFORMER_LOG_LEVEL": "logging.level",
            "SVG_TRANSFORMER_TEMP_DIR": "paths.temp_dir",
            "SVG_TRANSFORMER_CACHE_DIR": "paths.cache_dir",
            "SVG_TRANSFORMER_STRICT_MODE": "validation.strict_mode",
        }
        
        for env_var, config_key in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                # Convert boolean strings
                if value.lower() in ("true", "false"):
                    value = value.lower() == "true"
                self.set(config_key, value)
    
    def _deep_merge(self, base: Dict[str, Any], update: Dict[str, Any]) -> None:
        """Deep merge update dictionary into base dictionary.
        
        Args:
            base: Base dictionary to merge into
            update: Dictionary with updates
        """
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value