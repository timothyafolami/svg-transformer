"""Tests for external reference resolver functionality."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
import tempfile
import base64

from svg_transformer.core.reference_resolver import ExternalReferenceResolver
from svg_transformer.utils.config import DefaultConfigManager
from svg_transformer.models.document import ExternalReference
from svg_transformer.exceptions import ExternalReferenceError


class TestExternalReferenceResolver:
    """Test cases for external reference resolver."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a default configuration manager."""
        return DefaultConfigManager()
    
    @pytest.fixture
    def resolver(self, config_manager):
        """Create a reference resolver instance."""
        return ExternalReferenceResolver(config_manager)
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    def test_data_uri_resolution(self, resolver):
        """Test resolution of data URI references."""
        # Base64 encoded data URI
        data_content = "Hello, World!"
        encoded_content = base64.b64encode(data_content.encode()).decode()
        data_uri = f"data:text/plain;base64,{encoded_content}"
        
        ref = ExternalReference(type='text', url=data_uri)
        resolved_ref = resolver.resolve_reference(ref)
        
        assert resolved_ref.resolved
        assert resolved_ref.content == data_content.encode()
        assert resolved_ref.mime_type == 'text/plain'
    
    def test_data_uri_without_base64(self, resolver):
        """Test resolution of data URI without base64 encoding."""
        data_uri = "data:text/plain,Hello%2C%20World%21"
        
        ref = ExternalReference(type='text', url=data_uri)
        resolved_ref = resolver.resolve_reference(ref)
        
        assert resolved_ref.resolved
        assert resolved_ref.content == b"Hello, World!"
        assert resolved_ref.mime_type == 'text/plain'
    
    def test_data_uri_with_default_mime_type(self, resolver):
        """Test data URI with default MIME type."""
        data_uri = "data:,Hello%20World"
        
        ref = ExternalReference(type='text', url=data_uri)
        resolved_ref = resolver.resolve_reference(ref)
        
        assert resolved_ref.resolved
        assert resolved_ref.mime_type == 'text/plain'
    
    def test_local_file_resolution(self, resolver, temp_dir):
        """Test resolution of local file references."""
        # Create a test file
        test_file = temp_dir / "test.css"
        test_content = "body { margin: 0; }"
        test_file.write_text(test_content)
        
        ref = ExternalReference(type='stylesheet', url=str(test_file))
        resolved_ref = resolver.resolve_reference(ref)
        
        assert resolved_ref.resolved
        assert resolved_ref.content == test_content.encode()
        assert resolved_ref.mime_type == 'text/css'
        # Use resolve() to handle path differences on macOS
        assert resolved_ref.local_path.resolve() == test_file.resolve()
    
    def test_local_file_with_fragment(self, resolver, temp_dir):
        """Test resolution of local file with fragment identifier."""
        # Create a test SVG file
        test_file = temp_dir / "symbols.svg"
        test_content = '<svg><symbol id="star">...</symbol></svg>'
        test_file.write_text(test_content)
        
        ref = ExternalReference(type='symbol', url=f"{test_file}#star")
        resolved_ref = resolver.resolve_reference(ref)
        
        assert resolved_ref.resolved
        assert resolved_ref.content == test_content.encode()
        assert "#star" in resolved_ref.url
    
    def test_relative_path_resolution(self, resolver, temp_dir):
        """Test resolution of relative file paths."""
        # Create directory structure
        css_dir = temp_dir / "css"
        css_dir.mkdir()
        css_file = css_dir / "styles.css"
        css_file.write_text("body { color: red; }")
        
        # Create base file in parent directory
        base_file = temp_dir / "index.html"
        
        ref = ExternalReference(type='stylesheet', url='css/styles.css')
        resolved_ref = resolver.resolve_reference(ref, base_file)
        
        assert resolved_ref.resolved
        # Use resolve() to handle path differences on macOS
        assert resolved_ref.local_path.resolve() == css_file.resolve()
    
    def test_missing_local_file(self, resolver):
        """Test handling of missing local files."""
        ref = ExternalReference(type='stylesheet', url='/nonexistent/file.css')
        
        with pytest.raises(ExternalReferenceError) as exc_info:
            resolver.resolve_reference(ref)
        
        assert "Failed to resolve reference" in str(exc_info.value)
    
    @patch('svg_transformer.core.reference_resolver.urlopen')
    def test_remote_url_resolution(self, mock_urlopen, resolver):
        """Test resolution of remote URL references."""
        # Mock HTTP response
        mock_response = Mock()
        mock_response.read.return_value = b'body { margin: 0; }'
        mock_response.headers = {'Content-Type': 'text/css; charset=utf-8'}
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=None)
        mock_urlopen.return_value = mock_response
        
        ref = ExternalReference(type='stylesheet', url='https://example.com/styles.css')
        resolved_ref = resolver.resolve_reference(ref)
        
        assert resolved_ref.resolved
        assert resolved_ref.content == b'body { margin: 0; }'
        assert resolved_ref.mime_type == 'text/css'
        mock_urlopen.assert_called_once()
    
    @patch('svg_transformer.core.reference_resolver.urlopen')
    def test_remote_url_failure(self, mock_urlopen, resolver):
        """Test handling of remote URL failures."""
        from urllib.error import HTTPError
        
        mock_urlopen.side_effect = HTTPError(
            url='https://example.com/missing.css',
            code=404,
            msg='Not Found',
            hdrs={},
            fp=None
        )
        
        ref = ExternalReference(type='stylesheet', url='https://example.com/missing.css')
        
        with pytest.raises(ExternalReferenceError) as exc_info:
            resolver.resolve_reference(ref)
        
        assert "Failed to download remote reference" in str(exc_info.value)
    
    def test_multiple_references_resolution(self, resolver, temp_dir):
        """Test resolution of multiple references."""
        # Create test files
        css_file = temp_dir / "styles.css"
        css_file.write_text("body { margin: 0; }")
        
        js_file = temp_dir / "script.js"
        js_file.write_text("console.log('hello');")
        
        references = [
            ExternalReference(type='stylesheet', url=str(css_file)),
            ExternalReference(type='script', url=str(js_file)),
            ExternalReference(type='text', url='data:text/plain,Hello')
        ]
        
        resolved_refs = resolver.resolve_references(references)
        
        assert len(resolved_refs) == 3
        assert all(ref.resolved for ref in resolved_refs)
    
    def test_caching_functionality(self, resolver, temp_dir):
        """Test reference caching."""
        # Create test file
        test_file = temp_dir / "cached.css"
        test_file.write_text("body { margin: 0; }")
        
        ref = ExternalReference(type='stylesheet', url=str(test_file))
        
        # First resolution
        resolved_ref1 = resolver.resolve_reference(ref)
        
        # Second resolution should use cache
        resolved_ref2 = resolver.resolve_reference(ref)
        
        assert resolved_ref1.resolved
        assert resolved_ref2.resolved
        assert resolved_ref1.content == resolved_ref2.content
        
        # Check cache stats
        stats = resolver.get_cache_stats()
        assert stats['memory_cache_size'] > 0
    
    def test_circular_reference_detection(self, resolver):
        """Test detection of circular references."""
        # This is a bit tricky to test without actual circular files
        # We'll simulate it by creating a reference that would cause recursion
        ref = ExternalReference(type='stylesheet', url='circular.css')
        
        # Manually add to resolution stack to simulate circular reference
        cache_key = resolver._get_cache_key('circular.css', None)
        resolver._resolution_stack.add(cache_key)
        
        with pytest.raises(ExternalReferenceError) as exc_info:
            resolver.resolve_reference(ref)
        
        assert "Circular reference detected" in str(exc_info.value)
    
    def test_mime_type_detection(self, resolver):
        """Test MIME type detection for various file types."""
        test_cases = [
            ('test.css', 'text/css'),
            ('test.js', 'application/javascript'),
            ('test.svg', 'image/svg+xml'),
            ('test.png', 'image/png'),
            ('test.ttf', 'font/ttf'),
            ('test.woff2', 'font/woff2'),
            ('test.unknown', 'application/octet-stream')
        ]
        
        for filename, expected_mime in test_cases:
            path = Path(filename)
            mime_type = resolver._get_mime_type(path)
            assert mime_type == expected_mime
    
    def test_css_reference_resolution(self, resolver):
        """Test resolution of references within CSS content."""
        css_content = """
        @import url('fonts.css');
        .background {
            background-image: url('images/bg.png');
        }
        .icon {
            background: url(data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=);
        }
        """
        
        base_url = "https://example.com/css/"
        
        # Mock the resolve_reference method for this test
        original_resolve = resolver.resolve_reference
        
        def mock_resolve(ref, base_path=None):
            if 'bg.png' in ref.url:
                return ExternalReference(
                    type='image',
                    url=ref.url,
                    resolved=True,
                    content=b'fake-png-content',
                    mime_type='image/png'
                )
            return original_resolve(ref, base_path)
        
        resolver.resolve_reference = mock_resolve
        
        resolved_css = resolver.resolve_css_references(css_content, base_url)
        
        # Should contain data URI for resolved image
        assert 'data:image/png;base64,' in resolved_css
        # Should preserve existing data URIs
        assert 'data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=' in resolved_css
    
    def test_reference_validation(self, resolver, temp_dir):
        """Test reference validation."""
        # Valid reference
        valid_file = temp_dir / "valid.css"
        valid_file.write_text("body { margin: 0; }")
        valid_ref = ExternalReference(type='stylesheet', url=str(valid_file))
        
        assert resolver.validate_reference(valid_ref)
        
        # Invalid reference
        invalid_ref = ExternalReference(type='stylesheet', url='/nonexistent.css')
        assert not resolver.validate_reference(invalid_ref)
    
    def test_reference_info(self, resolver):
        """Test getting reference information."""
        test_cases = [
            {
                'ref': ExternalReference(type='stylesheet', url='https://example.com/styles.css'),
                'expected': {
                    'is_data_uri': False,
                    'is_local': False,
                    'is_remote': True,
                    'has_fragment': False,
                    'estimated_mime_type': 'text/css'
                }
            },
            {
                'ref': ExternalReference(type='image', url='data:image/png;base64,abc123'),
                'expected': {
                    'is_data_uri': True,
                    'is_local': False,
                    'is_remote': False,
                    'has_fragment': False,
                    'estimated_mime_type': 'image/png'
                }
            },
            {
                'ref': ExternalReference(type='symbol', url='symbols.svg#star'),
                'expected': {
                    'is_data_uri': False,
                    'is_local': True,
                    'is_remote': False,
                    'has_fragment': True,
                    'estimated_mime_type': 'image/svg+xml'
                }
            }
        ]
        
        for case in test_cases:
            info = resolver.get_reference_info(case['ref'])
            for key, expected_value in case['expected'].items():
                assert info[key] == expected_value, f"Failed for {key} in {case['ref'].url}"
    
    def test_cache_management(self, resolver):
        """Test cache management operations."""
        # Add some items to cache
        ref1 = ExternalReference(type='text', url='data:text/plain,test1')
        ref2 = ExternalReference(type='text', url='data:text/plain,test2')
        
        resolver.resolve_reference(ref1)
        resolver.resolve_reference(ref2)
        
        stats = resolver.get_cache_stats()
        assert stats['memory_cache_size'] == 2
        
        # Clear cache
        resolver.clear_cache()
        
        stats = resolver.get_cache_stats()
        assert stats['memory_cache_size'] == 0
    
    def test_invalid_data_uri(self, resolver):
        """Test handling of invalid data URIs."""
        invalid_data_uri = "data:invalid-format"
        ref = ExternalReference(type='text', url=invalid_data_uri)
        
        with pytest.raises(ExternalReferenceError) as exc_info:
            resolver.resolve_reference(ref)
        
        assert "Failed to parse data URI" in str(exc_info.value)


@pytest.mark.integration
class TestReferenceResolverIntegration:
    """Integration tests for reference resolver."""
    
    @pytest.fixture
    def config_manager(self):
        """Create a configuration manager with caching enabled."""
        config = DefaultConfigManager()
        # Enable caching for integration tests
        with tempfile.TemporaryDirectory() as temp_dir:
            config.set('paths.cache_dir', temp_dir)
            yield config
    
    @pytest.fixture
    def resolver(self, config_manager):
        """Create a reference resolver with caching."""
        return ExternalReferenceResolver(config_manager)
    
    def test_complex_reference_resolution(self, resolver, tmp_path):
        """Test resolution of complex reference scenarios."""
        # Create a complex directory structure
        project_dir = tmp_path / "project"
        project_dir.mkdir()
        
        css_dir = project_dir / "css"
        css_dir.mkdir()
        
        images_dir = project_dir / "images"
        images_dir.mkdir()
        
        fonts_dir = project_dir / "fonts"
        fonts_dir.mkdir()
        
        # Create test files
        main_css = css_dir / "main.css"
        main_css.write_text("""
        @import url('components.css');
        body {
            background-image: url('../images/bg.png');
            font-family: 'CustomFont';
        }
        """)
        
        components_css = css_dir / "components.css"
        components_css.write_text(".button { color: blue; }")
        
        bg_image = images_dir / "bg.png"
        bg_image.write_bytes(b"fake-png-data")
        
        font_file = fonts_dir / "custom.woff2"
        font_file.write_bytes(b"fake-font-data")
        
        # Create references
        references = [
            ExternalReference(type='stylesheet', url='css/main.css'),
            ExternalReference(type='stylesheet', url='css/components.css'),
            ExternalReference(type='image', url='images/bg.png'),
            ExternalReference(type='font', url='fonts/custom.woff2'),
            ExternalReference(type='text', url='data:text/plain,embedded-data')
        ]
        
        # Resolve all references
        resolved_refs = resolver.resolve_references(references, project_dir / "index.html")
        
        # Verify all references were resolved
        assert len(resolved_refs) == 5
        assert all(ref.resolved for ref in resolved_refs)
        
        # Verify content types
        css_refs = [ref for ref in resolved_refs if ref.mime_type == 'text/css']
        assert len(css_refs) == 2
        
        image_refs = [ref for ref in resolved_refs if ref.mime_type == 'image/png']
        assert len(image_refs) == 1
        
        font_refs = [ref for ref in resolved_refs if ref.mime_type == 'font/woff2']
        assert len(font_refs) == 1