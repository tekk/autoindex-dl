"""Tests for aria2_cli.py core functions."""

import pytest
import os
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, mock_open, MagicMock
import responses

from autoindex_dl.aria2_cli import (
    normalize_dir_url,
    fetch_html,
    is_same_subtree,
    extract_links,
    ensure_local_dir,
    url_to_relpath,
    filename_from_url,
    aria2_download,
    check_aria2,
    crawl_and_download,
)


class TestUrlUtilities:
    """Test URL handling utilities."""

    def test_normalize_dir_url(self):
        """Test URL normalization."""
        # URL without trailing slash
        assert normalize_dir_url("https://example.com/path") == "https://example.com/path/"
        
        # URL with trailing slash
        assert normalize_dir_url("https://example.com/path/") == "https://example.com/path/"
        
        # URL with query parameters
        assert normalize_dir_url("https://example.com/path?sort=name") == "https://example.com/path/?sort=name"
        
        # URL with fragment (should be removed)
        assert normalize_dir_url("https://example.com/path#section") == "https://example.com/path/"

    def test_is_same_subtree(self):
        """Test subtree validation."""
        base = "https://example.com/files/"
        
        # Same subtree
        assert is_same_subtree("https://example.com/files/subdir/", base) is True
        assert is_same_subtree("https://example.com/files/file.txt", base) is True
        
        # Different subtree
        assert is_same_subtree("https://example.com/other/", base) is False
        assert is_same_subtree("https://other.com/files/", base) is False

    def test_url_to_relpath(self):
        """Test relative path extraction."""
        base = "https://example.com/files/"
        
        # File in root
        assert url_to_relpath("https://example.com/files/file.txt", base) == "file.txt"
        
        # File in subdirectory
        assert url_to_relpath("https://example.com/files/subdir/file.txt", base) == "subdir/file.txt"
        
        # Directory
        assert url_to_relpath("https://example.com/files/subdir/", base) == "subdir/"
        
        # Different host should raise error
        with pytest.raises(ValueError, match="URL outside base host"):
            url_to_relpath("https://other.com/files/file.txt", base)
        
        # Different path should raise error
        with pytest.raises(ValueError, match="URL outside base path"):
            url_to_relpath("https://example.com/other/file.txt", base)

    def test_filename_from_url(self):
        """Test filename extraction from URL."""
        assert filename_from_url("https://example.com/files/document.pdf") == "document.pdf"
        assert filename_from_url("https://example.com/files/archive.tar.gz") == "archive.tar.gz"
        assert filename_from_url("https://example.com/files/") == "downloaded.file"
        assert filename_from_url("https://example.com/") == "downloaded.file"


class TestHtmlParsing:
    """Test HTML parsing functionality."""

    def test_extract_links(self, sample_autoindex_html):
        """Test extracting links from autoindex HTML."""
        base_url = "https://example.com/files/"
        dirs, files = extract_links(base_url, sample_autoindex_html)
        
        # Should find directories (including parent directory from ../)
        assert len(dirs) >= 1
        assert "https://example.com/files/subdir/" in dirs
        
        # Should find two files
        assert len(files) == 2
        assert "https://example.com/files/file1.txt" in files
        assert "https://example.com/files/file2.pdf" in files

    def test_extract_links_with_various_hrefs(self):
        """Test extracting links with various href types."""
        html = """
        <html><body>
        <a href="../">Parent</a>
        <a href="subdir/">Subdirectory/</a>
        <a href="file.txt">File</a>
        <a href="mailto:test@example.com">Email</a>
        <a href="javascript:void(0)">JS Link</a>
        <a href="#anchor">Anchor</a>
        <a href="">Empty</a>
        <a href="   ">Whitespace</a>
        </body></html>
        """
        base_url = "https://example.com/files/"
        dirs, files = extract_links(base_url, html)
        
        # Should find directories (including resolved parent from ../)
        assert len(dirs) >= 1
        assert "https://example.com/files/subdir/" in dirs
        
        # Should find one file
        assert len(files) == 1
        assert "https://example.com/files/file.txt" in files
        assert len(files) == 1
        assert "https://example.com/files/file.txt" in files

    def test_extract_links_handles_duplicates(self):
        """Test that duplicate links are handled correctly."""
        html = """
        <html><body>
        <a href="file.txt">File 1</a>
        <a href="file.txt">File 2 (duplicate)</a>
        <a href="subdir/">Directory 1</a>
        <a href="subdir/">Directory 2 (duplicate)</a>
        </body></html>
        """
        base_url = "https://example.com/files/"
        dirs, files = extract_links(base_url, html)
        
        # Should not have duplicates
        assert len(dirs) == 1
        assert len(files) == 1


class TestFileOperations:
    """Test file and directory operations."""

    def test_ensure_local_dir(self, temp_dir):
        """Test local directory creation."""
        # Simple subdirectory
        result = ensure_local_dir(str(temp_dir), "subdir")
        expected = os.path.join(str(temp_dir), "subdir")
        assert result == expected
        assert os.path.exists(result)
        assert os.path.isdir(result)
        
        # Nested subdirectory
        result = ensure_local_dir(str(temp_dir), "nested/deep/path")
        expected = os.path.join(str(temp_dir), "nested", "deep", "path")
        assert result == expected
        assert os.path.exists(result)
        assert os.path.isdir(result)
        
        # Empty relative directory
        result = ensure_local_dir(str(temp_dir), "")
        assert result == str(temp_dir)


class TestNetworking:
    """Test network operations."""

    @responses.activate
    def test_fetch_html_success(self):
        """Test successful HTML fetching."""
        url = "https://example.com/test/"
        html_content = "<html><body>Test content</body></html>"
        
        responses.add(
            responses.GET,
            url,
            body=html_content,
            status=200,
            content_type="text/html"
        )
        
        result = fetch_html(url)
        assert result == html_content

    @responses.activate
    def test_fetch_html_error(self):
        """Test HTML fetching with HTTP error."""
        url = "https://example.com/test/"
        
        responses.add(
            responses.GET,
            url,
            status=404
        )
        
        with pytest.raises(Exception):  # requests.exceptions.HTTPError
            fetch_html(url)

    @responses.activate
    def test_fetch_html_with_custom_timeout(self):
        """Test HTML fetching with custom timeout."""
        url = "https://example.com/test/"
        html_content = "<html><body>Test content</body></html>"
        
        responses.add(
            responses.GET,
            url,
            body=html_content,
            status=200,
            content_type="text/html"
        )
        
        result = fetch_html(url, timeout=10)
        assert result == html_content


class TestAria2Integration:
    """Test aria2 integration."""

    @patch("subprocess.run")
    def test_check_aria2_success(self, mock_run):
        """Test successful aria2 check."""
        mock_run.return_value.returncode = 0
        
        # Should not raise any exception
        check_aria2()
        
        # Verify subprocess was called correctly
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert args[0] == "aria2c"
        assert "--version" in args

    @patch("subprocess.run")
    def test_check_aria2_not_found(self, mock_run):
        """Test aria2 not found."""
        mock_run.side_effect = FileNotFoundError("aria2c not found")
        
        with pytest.raises(SystemExit) as exc_info:
            check_aria2()
        
        assert exc_info.value.code == 2

    @patch("subprocess.run")
    def test_check_aria2_error(self, mock_run):
        """Test aria2 check with error."""
        mock_run.side_effect = subprocess.CalledProcessError(1, "aria2c")
        
        with pytest.raises(SystemExit) as exc_info:
            check_aria2()
        
        assert exc_info.value.code == 2

    @patch("subprocess.run")
    @patch("builtins.print")
    def test_aria2_download_success(self, mock_print, mock_run):
        """Test successful aria2 download."""
        mock_run.return_value.returncode = 0
        
        result = aria2_download(
            "https://example.com/file.txt",
            "/tmp/dest",
            "file.txt",
            ["--max-tries=3"]
        )
        
        assert result == 0
        mock_run.assert_called_once()
        
        # Check command arguments
        args = mock_run.call_args[0][0]
        assert args[0] == "aria2c"
        assert "https://example.com/file.txt" in args
        assert "--dir" in args
        assert "/tmp/dest" in args
        assert "--out" in args
        assert "file.txt" in args
        assert "--max-tries=3" in args

    @patch("subprocess.run")
    def test_aria2_download_failure(self, mock_run):
        """Test failed aria2 download."""
        mock_run.return_value.returncode = 1
        
        result = aria2_download(
            "https://example.com/file.txt",
            "/tmp/dest",
            "file.txt",
            None
        )
        
        assert result == 1

    @patch("subprocess.run")
    def test_aria2_download_with_extra_args(self, mock_run):
        """Test aria2 download with extra arguments."""
        mock_run.return_value.returncode = 0
        
        aria2_download(
            "https://example.com/file.txt",
            "/tmp/dest",
            "file.txt",
            ["--timeout=60", "--retry-wait=5"]
        )
        
        args = mock_run.call_args[0][0]
        assert "--timeout=60" in args
        assert "--retry-wait=5" in args


class TestIntegration:
    """Test integration functionality."""

    @patch("autoindex_dl.aria2_cli.check_aria2")
    @patch("autoindex_dl.aria2_cli.fetch_html")
    @patch("autoindex_dl.aria2_cli.aria2_download")
    @patch("autoindex_dl.aria2_cli.ensure_local_dir")
    @patch("os.path.exists")
    @patch("time.sleep")
    def test_crawl_and_download_basic(
        self, 
        mock_sleep, 
        mock_exists, 
        mock_ensure_dir, 
        mock_aria2_download, 
        mock_fetch_html, 
        mock_check_aria2,
        sample_autoindex_html
    ):
        """Test basic crawl and download functionality."""
        mock_check_aria2.return_value = None
        mock_fetch_html.return_value = sample_autoindex_html
        mock_ensure_dir.return_value = "/tmp/dest/subdir"
        mock_exists.return_value = False  # Files don't exist
        mock_aria2_download.return_value = 0  # Success
        
        crawl_and_download(
            "https://example.com/files/",
            "/tmp/dest",
            0.1,  # delay
            []  # extra args
        )
        
        # Should have checked for aria2
        mock_check_aria2.assert_called_once()
        
        # Should have fetched HTML at least once
        assert mock_fetch_html.call_count >= 1
        
        # Should have tried to download files
        assert mock_aria2_download.call_count >= 1

    @patch("autoindex_dl.aria2_cli.check_aria2")
    @patch("autoindex_dl.aria2_cli.fetch_html")
    @patch("autoindex_dl.aria2_cli.aria2_download")
    @patch("autoindex_dl.aria2_cli.ensure_local_dir")
    @patch("os.path.exists")
    def test_crawl_and_download_skip_existing(
        self, 
        mock_exists, 
        mock_ensure_dir, 
        mock_aria2_download, 
        mock_fetch_html, 
        mock_check_aria2,
        sample_autoindex_html
    ):
        """Test that existing files are skipped."""
        mock_check_aria2.return_value = None
        mock_fetch_html.return_value = sample_autoindex_html
        mock_ensure_dir.return_value = "/tmp/dest"
        mock_exists.return_value = True  # Files already exist
        
        crawl_and_download(
            "https://example.com/files/",
            "/tmp/dest",
            0.0,  # no delay
            []
        )
        
        # Should not have downloaded anything
        mock_aria2_download.assert_not_called()

    @patch("autoindex_dl.aria2_cli.check_aria2")
    @patch("autoindex_dl.aria2_cli.fetch_html")
    def test_crawl_and_download_fetch_error(
        self, 
        mock_fetch_html, 
        mock_check_aria2
    ):
        """Test handling of fetch errors."""
        mock_check_aria2.return_value = None
        mock_fetch_html.side_effect = Exception("Network error")
        
        # Should not raise exception, just continue
        crawl_and_download(
            "https://example.com/files/",
            "/tmp/dest",
            0.0,
            []
        )