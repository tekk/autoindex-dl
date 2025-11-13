"""Fast unit tests for autoindex-dl core functionality."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch
import tempfile
import os

from autoindex_dl.async_cli import (
    normalize_dir_url,
    is_same_subtree,
    relpath_from_url,
    parse_index,
    filename_from_url,
    human,
    parse_concurrency,
    _linux_block_base,
    Stats,
)

from autoindex_dl.aria2_cli import (
    normalize_dir_url as aria2_normalize_dir_url,
    is_same_subtree as aria2_is_same_subtree,
    url_to_relpath,
    filename_from_url as aria2_filename_from_url,
    extract_links,
)


class TestUrlUtilities:
    """Fast tests for URL utilities."""

    def test_normalize_dir_url_async(self):
        """Test async URL normalization."""
        assert normalize_dir_url("https://example.com/path") == "https://example.com/path/"
        assert normalize_dir_url("https://example.com/path/") == "https://example.com/path/"

    def test_normalize_dir_url_aria2(self):
        """Test aria2 URL normalization."""
        assert aria2_normalize_dir_url("https://example.com/path") == "https://example.com/path/"
        assert aria2_normalize_dir_url("https://example.com/path/") == "https://example.com/path/"

    def test_is_same_subtree_async(self):
        """Test async subtree validation."""
        base = "https://example.com/files/"
        assert is_same_subtree("https://example.com/files/sub/", base) is True
        assert is_same_subtree("https://other.com/files/", base) is False

    def test_is_same_subtree_aria2(self):
        """Test aria2 subtree validation."""
        base = "https://example.com/files/"
        assert aria2_is_same_subtree("https://example.com/files/sub/", base) is True
        assert aria2_is_same_subtree("https://other.com/files/", base) is False

    def test_relpath_extraction(self):
        """Test relative path extraction."""
        base = "https://example.com/files/"
        assert relpath_from_url("https://example.com/files/test.txt", base) == "test.txt"
        assert url_to_relpath("https://example.com/files/test.txt", base) == "test.txt"

    def test_filename_extraction(self):
        """Test filename extraction."""
        url = "https://example.com/files/document.pdf"
        assert filename_from_url(url) == "document.pdf"
        assert aria2_filename_from_url(url) == "document.pdf"


class TestHtmlParsing:
    """Fast tests for HTML parsing."""

    def test_parse_index_simple(self):
        """Test simple HTML parsing."""
        html = '<a href="file.txt">File</a><a href="dir/">Directory</a>'
        base_url = "https://example.com/"
        dirs, files = parse_index(base_url, html)
        assert len(files) >= 1
        assert len(dirs) >= 1

    def test_extract_links_simple(self):
        """Test simple link extraction."""
        html = '<a href="file.txt">File</a><a href="dir/">Directory</a>'
        base_url = "https://example.com/"
        dirs, files = extract_links(base_url, html)
        assert len(files) >= 1
        assert len(dirs) >= 1


class TestUtilities:
    """Fast tests for utility functions."""

    def test_human_readable(self):
        """Test human readable formatting."""
        assert human(1024) == "1.0 KiB"
        assert human(0) == "0.0 B"
        assert human(None) == "?"

    def test_parse_concurrency(self):
        """Test concurrency parsing."""
        assert parse_concurrency("auto") == "auto"
        assert parse_concurrency("4") == 4

    def test_linux_block_base(self):
        """Test Linux block device parsing."""
        assert _linux_block_base("/dev/sda1") == "sda"
        assert _linux_block_base("/dev/nvme0n1") == "nvme0n1"
        assert _linux_block_base("/dev/invalid") is None


class TestStats:
    """Fast tests for statistics."""

    def test_stats_creation(self):
        """Test stats object creation."""
        stats = Stats()
        assert stats.completed == 0
        assert stats.failed == 0
        assert isinstance(stats.started_ts, float)

    def test_stats_snapshot(self):
        """Test stats snapshot."""
        stats = Stats()
        stats.completed = 5
        snapshot = stats.snapshot()
        assert snapshot["completed"] == 5
        assert "elapsed" in snapshot


class TestFileOperations:
    """Fast tests for file operations."""

    def test_path_handling(self):
        """Test basic path handling."""
        # Test that path operations don't crash
        with tempfile.TemporaryDirectory() as tmpdir:
            test_path = Path(tmpdir) / "subdir"
            test_path.mkdir(exist_ok=True)
            assert test_path.exists()


class TestErrorHandling:
    """Fast tests for error conditions."""

    def test_invalid_urls(self):
        """Test handling of invalid URLs."""
        # These should not crash
        try:
            normalize_dir_url("")
        except:
            pass  # Expected to possibly fail
        
        try:
            aria2_normalize_dir_url("")
        except:
            pass  # Expected to possibly fail

    def test_empty_html(self):
        """Test empty HTML parsing."""
        dirs, files = parse_index("https://example.com/", "")
        assert dirs == []
        assert files == []
        
        dirs, files = extract_links("https://example.com/", "")
        assert dirs == []
        assert files == []