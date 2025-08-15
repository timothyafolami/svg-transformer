"""External reference resolver implementation."""

import hashlib
import mimetypes
import re
import base64
from pathlib import Path
from typing import Dict, List, Optional, Set
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
from urllib.parse import urljoin, urlparse

from .interfaces import ConfigManager
from ..models.document import ExternalReference
from ..exceptions import ExternalReferenceError


class ExternalReferenceResolver:
    """Resolves external references in SVG documents."""
    
    # Common MIME types for SVG resources
    MIME_TYPES = {
        '.css': 'text/css',
        '.js': 'application/javascript',
        '.json': 'application/json',
        '.svg': 'image/svg+xml',
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.webp': 'image/webp',
        '.ttf': 'font/ttf',
        '.otf': 'font/otf',
        '.woff': 'font/woff',
        '.woff2': 'font/woff2',
        '.eot': 'application/vnd.ms-fontobject'
    }
    
    def __init__(self, config_manager: ConfigManager):
        """Initialize reference resolver with configuration.
        
        Args:
            config_manager: Configuration manager instance
        """
        self.config = config_manager
        self.cache_enabled = config_manager.get('paths.cache_dir') is not None
        self.cache_dir = None
        if self.cache_enabled:
            cache_path = config_manager.get('paths.cache_dir')
            if cache_path:
                self.cache_dir = Path(cache_path)
                self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Internal cache for resolved references
        self._resolved_cache: Dict[str, ExternalReference] = {}
        
        # Track resolution attempts to avoid infinite loops
        self._resolution_stack: Set[str] = set()
    
    def resolve_references(self, references: List[ExternalReference], 
                         base_path: Optional[Path] = None) -> List[ExternalReference]:
        """Resolve multiple external references.
        
        Args:
            references: List of external references to resolve
            base_path: Base path for relative references
            
        Returns:
            List of resolved external references
        """
        resolved_refs = []
        
        for ref in references:
            try:
                resolved_ref = self.resolve_reference(ref, base_path)
                resolved_refs.append(resolved_ref)
            except ExternalReferenceError as e:
                # Log error but continue with other references
                unresolved_ref = ExternalReference(
                    type=ref.type,
                    url=ref.url,
                    resolved=False
                )
                resolved_refs.append(unresolved_ref)
        
        return resolved_refs
    
    def resolve_reference(self, ref: ExternalReference, 
                         base_path: Optional[Path] = None) -> ExternalReference:
        """Resolve a single external reference.
        
        Args:
            ref: External reference to resolve
            base_path: Base path for relative references
            
        Returns:
            Resolved external reference
            
        Raises:
            ExternalReferenceError: If reference cannot be resolved
        """
        # Check cache first
        cache_key = self._get_cache_key(ref.url, base_path)
        if cache_key in self._resolved_cache:
            return self._resolved_cache[cache_key]
        
        # Prevent infinite recursion
        if cache_key in self._resolution_stack:
            raise ExternalReferenceError(
                ref.url, 
                "Circular reference detected",
                {'type': ref.type}
            )
        
        self._resolution_stack.add(cache_key)
        
        resolved_ref = ExternalReference(
            type=ref.type,
            url=ref.url,
            resolved=False
        )
        
        try:
            if ref.is_data_uri():
                resolved_ref = self._resolve_data_uri(ref)
            elif ref.is_local():
                resolved_ref = self._resolve_local_reference(ref, base_path)
            else:
                resolved_ref = self._resolve_remote_reference(ref)
            
            # Cache the resolved reference
            self._resolved_cache[cache_key] = resolved_ref
            
        except Exception as e:
            raise ExternalReferenceError(
                ref.url,
                f"Failed to resolve reference: {e}",
                {'type': ref.type, 'base_path': str(base_path) if base_path else None}
            )
        finally:
            self._resolution_stack.discard(cache_key)
        
        return resolved_ref
    
    def _resolve_data_uri(self, ref: ExternalReference) -> ExternalReference:
        """Resolve a data URI reference.
        
        Args:
            ref: External reference with data URI
            
        Returns:
            Resolved external reference
        """
        try:
            # Parse data URI: data:[<mediatype>][;base64],<data>
            data_match = re.match(r'data:([^;,]+)?(;base64)?,(.+)', ref.url)
            if not data_match:
                raise ValueError("Invalid data URI format")
            
            mime_type = data_match.group(1) or 'text/plain'
            is_base64 = data_match.group(2) is not None
            data_part = data_match.group(3)
            
            if is_base64:
                content = base64.b64decode(data_part)
            else:
                # URL decode the data
                from urllib.parse import unquote
                content = unquote(data_part).encode('utf-8')
            
            return ExternalReference(
                type=ref.type,
                url=ref.url,
                resolved=True,
                content=content,
                mime_type=mime_type
            )
            
        except Exception as e:
            raise ExternalReferenceError(
                ref.url,
                f"Failed to parse data URI: {e}",
                {'type': ref.type}
            )
    
    def _resolve_local_reference(self, ref: ExternalReference, 
                                base_path: Optional[Path] = None) -> ExternalReference:
        """Resolve a local file reference.
        
        Args:
            ref: External reference to local file
            base_path: Base path for relative references
            
        Returns:
            Resolved external reference
        """
        try:
            # Handle fragment identifiers (e.g., file.svg#symbol1)
            url_parts = ref.url.split('#')
            file_path = url_parts[0]
            fragment = url_parts[1] if len(url_parts) > 1 else None
            
            # Resolve relative path
            if base_path and not Path(file_path).is_absolute():
                resolved_path = base_path.parent / file_path
            else:
                resolved_path = Path(file_path)
            
            resolved_path = resolved_path.resolve()
            
            if not resolved_path.exists():
                raise FileNotFoundError(f"File not found: {resolved_path}")
            
            # Read file content
            content = resolved_path.read_bytes()
            mime_type = self._get_mime_type(resolved_path)
            
            # For SVG files with fragments, we might need special handling
            final_url = ref.url
            if fragment:
                final_url = f"{resolved_path}#{fragment}"
            
            return ExternalReference(
                type=ref.type,
                url=final_url,
                local_path=resolved_path,
                resolved=True,
                content=content,
                mime_type=mime_type
            )
            
        except Exception as e:
            raise ExternalReferenceError(
                ref.url,
                f"Failed to resolve local reference: {e}",
                {'type': ref.type, 'base_path': str(base_path) if base_path else None}
            )
    
    def _resolve_remote_reference(self, ref: ExternalReference) -> ExternalReference:
        """Resolve a remote URL reference.
        
        Args:
            ref: External reference to remote URL
            
        Returns:
            Resolved external reference
        """
        # Check cache first if enabled
        if self.cache_enabled and self.cache_dir:
            cached_file = self._get_cached_file(ref.url)
            if cached_file and cached_file.exists():
                try:
                    content = cached_file.read_bytes()
                    mime_type = self._get_mime_type(cached_file)
                    return ExternalReference(
                        type=ref.type,
                        url=ref.url,
                        local_path=cached_file,
                        resolved=True,
                        content=content,
                        mime_type=mime_type
                    )
                except Exception:
                    # If cached file is corrupted, continue to download
                    pass
        
        # Download from remote URL
        try:
            with urlopen(ref.url, timeout=30) as response:
                content = response.read()
                mime_type = response.headers.get('Content-Type', '').split(';')[0]
                
                # Cache the downloaded content if caching is enabled
                cached_path = None
                if self.cache_enabled and self.cache_dir:
                    cached_path = self._cache_content(ref.url, content)
                
                return ExternalReference(
                    type=ref.type,
                    url=ref.url,
                    local_path=cached_path,
                    resolved=True,
                    content=content,
                    mime_type=mime_type or self._guess_mime_type_from_url(ref.url)
                )
                
        except (URLError, HTTPError) as e:
            raise ExternalReferenceError(
                ref.url,
                f"Failed to download remote reference: {e}"
            )
    
    def _get_cache_key(self, url: str, base_path: Optional[Path] = None) -> str:
        """Generate cache key for reference.
        
        Args:
            url: Reference URL
            base_path: Base path for relative references
            
        Returns:
            Cache key string
        """
        key_parts = [url]
        if base_path:
            key_parts.append(str(base_path))
        
        key_string = '|'.join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _get_cached_file(self, url: str) -> Optional[Path]:
        """Get cached file path for URL.
        
        Args:
            url: URL to get cached file for
            
        Returns:
            Path to cached file or None
        """
        if not self.cache_dir:
            return None
        
        # Create safe filename from URL
        url_hash = hashlib.md5(url.encode()).hexdigest()
        parsed_url = urlparse(url)
        
        # Try to preserve file extension
        path_parts = parsed_url.path.split('/')
        if path_parts and '.' in path_parts[-1]:
            extension = '.' + path_parts[-1].split('.')[-1]
        else:
            extension = ''
        
        filename = f"{url_hash}{extension}"
        return self.cache_dir / filename
    
    def _cache_content(self, url: str, content: bytes) -> Optional[Path]:
        """Cache downloaded content.
        
        Args:
            url: URL of the content
            content: Content bytes to cache
            
        Returns:
            Path to cached file or None
        """
        if not self.cache_dir:
            return None
        
        try:
            cached_file = self._get_cached_file(url)
            if cached_file:
                cached_file.write_bytes(content)
                return cached_file
        except Exception:
            # Caching failed, but don't fail the whole operation
            pass
        
        return None
    
    def _get_mime_type(self, file_path: Path) -> str:
        """Get MIME type for file.
        
        Args:
            file_path: Path to file
            
        Returns:
            MIME type string
        """
        extension = file_path.suffix.lower()
        
        # Check our custom MIME types first
        if extension in self.MIME_TYPES:
            return self.MIME_TYPES[extension]
        
        # Fall back to system MIME type detection
        mime_type, _ = mimetypes.guess_type(str(file_path))
        return mime_type or 'application/octet-stream'
    
    def _guess_mime_type_from_url(self, url: str) -> str:
        """Guess MIME type from URL.
        
        Args:
            url: URL to guess MIME type for
            
        Returns:
            MIME type string
        """
        parsed_url = urlparse(url)
        path = Path(parsed_url.path)
        return self._get_mime_type(path)
    
    def clear_cache(self) -> None:
        """Clear the resolution cache."""
        self._resolved_cache.clear()
    
    def get_cache_stats(self) -> Dict[str, int]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        stats = {
            'memory_cache_size': len(self._resolved_cache),
            'disk_cache_size': 0
        }
        
        if self.cache_dir and self.cache_dir.exists():
            stats['disk_cache_size'] = len(list(self.cache_dir.glob('*')))
        
        return stats
    
    def resolve_css_references(self, css_content: str, base_url: str) -> str:
        """Resolve references within CSS content.
        
        Args:
            css_content: CSS content string
            base_url: Base URL for resolving relative references
            
        Returns:
            CSS content with resolved references
        """
        # Find all url() references in CSS
        url_pattern = re.compile(r'url\(\s*["\']?([^"\')\s]+)["\']?\s*\)', re.IGNORECASE)
        
        def replace_url(match):
            url = match.group(1)
            
            # Skip data URIs and absolute URLs
            if url.startswith(('data:', 'http://', 'https://')):
                return match.group(0)
            
            try:
                # Resolve relative URL
                absolute_url = urljoin(base_url, url)
                
                # Create reference and try to resolve it
                ref = ExternalReference(type='unknown', url=absolute_url)
                resolved_ref = self.resolve_reference(ref)
                
                if resolved_ref.resolved and resolved_ref.content:
                    # Convert to data URI
                    mime_type = resolved_ref.mime_type or 'application/octet-stream'
                    encoded_content = base64.b64encode(resolved_ref.content).decode('ascii')
                    data_uri = f"data:{mime_type};base64,{encoded_content}"
                    return f"url('{data_uri}')"
                
            except Exception:
                # If resolution fails, keep original URL
                pass
            
            return match.group(0)
        
        return url_pattern.sub(replace_url, css_content)
    
    def validate_reference(self, ref: ExternalReference) -> bool:
        """Validate that a reference can be resolved.
        
        Args:
            ref: External reference to validate
            
        Returns:
            True if reference can be resolved
        """
        try:
            resolved_ref = self.resolve_reference(ref)
            return resolved_ref.resolved
        except Exception:
            return False
    
    def get_reference_info(self, ref: ExternalReference) -> Dict[str, any]:
        """Get information about a reference without fully resolving it.
        
        Args:
            ref: External reference to analyze
            
        Returns:
            Dictionary with reference information
        """
        is_data_uri = ref.is_data_uri()
        is_local = ref.is_local() and not is_data_uri  # Data URIs are not local files
        
        info = {
            'url': ref.url,
            'type': ref.type,
            'is_data_uri': is_data_uri,
            'is_local': is_local,
            'is_remote': not is_data_uri and not is_local,
            'estimated_mime_type': None,
            'has_fragment': '#' in ref.url
        }
        
        if ref.is_data_uri():
            # Try to extract MIME type from data URI
            data_match = re.match(r'data:([^;,]+)?', ref.url)
            if data_match:
                info['estimated_mime_type'] = data_match.group(1) or 'text/plain'
        else:
            info['estimated_mime_type'] = self._guess_mime_type_from_url(ref.url)
        
        return info