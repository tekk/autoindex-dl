"""Tests for async_cli.py core functions."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
import asyncio
import aiohttp
from urllib.parse import urlparse

from autoindex_dl.async_cli import (
    normalize_dir_url,
    is_same_subtree,
    relpath_from_url,
    parse_index,
    ensure_local_dir,
    filename_from_url,
    Stats,
    detect_default_concurrency,
    parse_concurrency,
    _linux_block_base,
    _linux_find_mount_device,
    human,
    term_cols,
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

    def test_relpath_from_url(self):
        """Test relative path extraction."""
        base = "https://example.com/files/"
        
        # File in root
        assert relpath_from_url("https://example.com/files/file.txt", base) == "file.txt"
        
        # File in subdirectory
        assert relpath_from_url("https://example.com/files/subdir/file.txt", base) == "subdir/file.txt"
        
        # Directory
        assert relpath_from_url("https://example.com/files/subdir/", base) == "subdir/"
        
        # Different host should raise error
        with pytest.raises(ValueError, match="URL outside base host"):
            relpath_from_url("https://other.com/files/file.txt", base)
        
        # Different path should raise error
        with pytest.raises(ValueError, match="URL outside base path"):
            relpath_from_url("https://example.com/other/file.txt", base)

    def test_filename_from_url(self):
        """Test filename extraction from URL."""
        assert filename_from_url("https://example.com/files/document.pdf") == "document.pdf"
        assert filename_from_url("https://example.com/files/archive.tar.gz") == "archive.tar.gz"
        assert filename_from_url("https://example.com/files/") == "downloaded.file"
        assert filename_from_url("https://example.com/") == "downloaded.file"


class TestHtmlParsing:
    """Test HTML parsing functionality."""

    def test_parse_index(self, sample_autoindex_html):
        """Test parsing of autoindex HTML."""
        base_url = "https://example.com/files/"
        dirs, files = parse_index(base_url, sample_autoindex_html)
        
        # Should find one directory
        assert len(dirs) == 1
        assert "https://example.com/files/subdir/" in dirs
        
        # Should find two files
        assert len(files) == 2
        assert "https://example.com/files/file1.txt" in files
        assert "https://example.com/files/file2.pdf" in files

    def test_parse_index_with_relative_links(self):
        """Test parsing HTML with relative links."""
        html = """
        <html><body>
        <a href="../">Parent</a>
        <a href="./current/">Current Dir</a>
        <a href="subdir/">Subdirectory/</a>
        <a href="file.txt">File</a>
        <a href="mailto:test@example.com">Email</a>
        <a href="javascript:void(0)">JS Link</a>
        <a href="#anchor">Anchor</a>
        </body></html>
        """
        base_url = "https://example.com/files/"
        dirs, files = parse_index(base_url, html)
        
        # Should find subdirectories (excluding parent and current)
        assert len(dirs) == 2  # current/ and subdir/
        assert "https://example.com/files/subdir/" in dirs
        
        # Should find one file
        assert len(files) == 1
        assert "https://example.com/files/file.txt" in files


class TestFileOperations:
    """Test file and directory operations."""

    def test_ensure_local_dir(self, temp_dir):
        """Test local directory creation."""
        # Simple subdirectory
        result = ensure_local_dir(temp_dir, "subdir")
        assert result == temp_dir / "subdir"
        assert result.exists()
        assert result.is_dir()
        
        # Nested subdirectory
        result = ensure_local_dir(temp_dir, "nested/deep/path")
        assert result == temp_dir / "nested" / "deep" / "path"
        assert result.exists()
        assert result.is_dir()
        
        # Empty relative directory
        result = ensure_local_dir(temp_dir, "")
        assert result == temp_dir
        
        # Root-like path with leading slash
        result = ensure_local_dir(temp_dir, "/absolute/looking")
        assert result == temp_dir / "absolute" / "looking"
        assert result.exists()


class TestStats:
    """Test statistics tracking."""

    @pytest.mark.asyncio
    async def test_stats_initialization(self):
        """Test Stats class initialization."""
        stats = Stats()
        assert stats.discovered_files == 0
        assert stats.discovered_dirs == 0
        assert stats.completed == 0
        assert stats.failed == 0
        assert stats.bytes_downloaded == 0
        assert isinstance(stats.started_ts, float)

    @pytest.mark.asyncio
    async def test_stats_increment(self):
        """Test stats incrementing."""
        stats = Stats()
        
        await stats.inc("completed", 5)
        assert stats.completed == 5
        
        await stats.inc("failed")
        assert stats.failed == 1
        
        await stats.add_bytes(1024)
        assert stats.bytes_downloaded == 1024

    def test_stats_snapshot(self):
        """Test stats snapshot functionality."""
        stats = Stats()
        stats.completed = 10
        stats.failed = 2
        stats.bytes_downloaded = 5000
        
        snapshot = stats.snapshot()
        assert snapshot["completed"] == 10
        assert snapshot["failed"] == 2
        assert snapshot["bytes_downloaded"] == 5000
        assert "elapsed" in snapshot
        assert isinstance(snapshot["elapsed"], float)


class TestConcurrencyDetection:
    """Test concurrency detection logic."""

    def test_linux_block_base(self):
        """Test Linux block device name parsing."""
        # NVMe devices
        assert _linux_block_base("/dev/nvme0n1") == "nvme0n1"
        assert _linux_block_base("/dev/nvme0n1p1") == "nvme0n1"
        
        # SATA devices
        assert _linux_block_base("/dev/sda") == "sda"
        assert _linux_block_base("/dev/sda1") == "sda"
        
        # Virtual devices
        assert _linux_block_base("/dev/vda") == "vda"
        assert _linux_block_base("/dev/vda1") == "vda"
        
        # Device mapper
        assert _linux_block_base("/dev/dm-0") == "dm-0"
        
        # MMC devices
        assert _linux_block_base("/dev/mmcblk0") == "mmcblk0"
        assert _linux_block_base("/dev/mmcblk0p1") == "mmcblk0"
        
        # Loop devices
        assert _linux_block_base("/dev/loop0") == "loop0"
        
        # Invalid devices
        assert _linux_block_base("/dev/invalid") is None
        assert _linux_block_base("/dev/") is None

    @patch("builtins.open", mock_open(read_data="/dev/sda1 / ext4 rw 0 0\n"))
    @patch("os.path.realpath")
    def test_linux_find_mount_device(self, mock_realpath, temp_dir):
        """Test finding mount device for a path."""
        mock_realpath.return_value = str(temp_dir)
        
        # Mock /proc/mounts content
        with patch("builtins.open", mock_open(read_data=f"/dev/sda1 {temp_dir} ext4 rw 0 0\n")):
            result = _linux_find_mount_device(temp_dir)
            assert result == "/dev/sda1"

    @patch("platform.system")
    def test_detect_default_concurrency_non_linux(self, mock_system, temp_dir):
        """Test concurrency detection on non-Linux systems."""
        mock_system.return_value = "Darwin"
        
        concurrency, note = detect_default_concurrency(temp_dir)
        assert concurrency == 4
        assert "Unknown device type" in note

    @patch("platform.system")
    @patch("builtins.open", mock_open(read_data="1"))
    @patch("autoindex_dl.async_cli._linux_find_mount_device")
    @patch("autoindex_dl.async_cli._linux_block_base")
    def test_detect_default_concurrency_hdd(self, mock_block_base, mock_find_mount, mock_system, temp_dir):
        """Test concurrency detection for HDD."""
        mock_system.return_value = "Linux"
        mock_find_mount.return_value = "/dev/sda1"
        mock_block_base.return_value = "sda"
        
        with patch("builtins.open", mock_open(read_data="1")):
            concurrency, note = detect_default_concurrency(temp_dir)
            assert concurrency == 1
            assert "rotational HDD" in note

    @patch("platform.system")
    @patch("builtins.open", mock_open(read_data="0"))
    @patch("autoindex_dl.async_cli._linux_find_mount_device")
    @patch("autoindex_dl.async_cli._linux_block_base")
    def test_detect_default_concurrency_ssd(self, mock_block_base, mock_find_mount, mock_system, temp_dir):
        """Test concurrency detection for SSD."""
        mock_system.return_value = "Linux"
        mock_find_mount.return_value = "/dev/sda1"
        mock_block_base.return_value = "sda"
        
        with patch("builtins.open", mock_open(read_data="0")):
            concurrency, note = detect_default_concurrency(temp_dir)
            assert concurrency == 4
            assert "non-rotational SSD" in note


class TestArgumentParsing:
    """Test command line argument parsing."""

    def test_parse_concurrency_valid(self):
        """Test valid concurrency parsing."""
        assert parse_concurrency("auto") == "auto"
        assert parse_concurrency("1") == 1
        assert parse_concurrency("8") == 8
        assert parse_concurrency(" 4 ") == 4

    def test_parse_concurrency_invalid(self):
        """Test invalid concurrency parsing."""
        with pytest.raises(Exception):  # argparse.ArgumentTypeError
            parse_concurrency("0")
        
        with pytest.raises(Exception):
            parse_concurrency("-1")
        
        with pytest.raises(Exception):
            parse_concurrency("invalid")
        
        with pytest.raises(Exception):
            parse_concurrency("1.5")


class TestUtilities:
    """Test utility functions."""

    def test_human_readable_bytes(self):
        """Test human readable byte formatting."""
        assert human(0) == "0.0 B"
        assert human(512) == "512.0 B"
        assert human(1024) == "1.0 KiB"
        assert human(1536) == "1.5 KiB"
        assert human(1024**2) == "1.0 MiB"
        assert human(1024**3) == "1.0 GiB"
        assert human(1024**4) == "1.0 TiB"
        assert human(None) == "?"

    @patch("os.get_terminal_size")
    def test_term_cols(self, mock_term_size):
        """Test terminal column detection."""
        mock_term_size.return_value.columns = 120
        assert term_cols() == 120
        
        # Test fallback when exception occurs
        mock_term_size.side_effect = Exception("No terminal")
        assert term_cols() == 80