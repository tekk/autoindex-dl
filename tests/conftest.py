"""Test configuration and shared fixtures."""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def sample_autoindex_html():
    """Sample HTML content from an Apache autoindex page."""
    return """
    <!DOCTYPE html>
    <html>
    <head><title>Index of /files/</title></head>
    <body>
    <h1>Index of /files/</h1>
    <table>
        <tr><th><a href="?C=N;O=D">Name</a></th><th><a href="?C=M;O=A">Last modified</a></th><th><a href="?C=S;O=A">Size</a></th><th><a href="?C=D;O=A">Description</a></th></tr>
        <tr><th colspan="4"><hr></th></tr>
        <tr><td><a href="../">Parent Directory</a></td><td>&nbsp;</td><td align="right">  - </td><td>&nbsp;</td></tr>
        <tr><td><a href="subdir/">subdir/</a></td><td align="right">2024-01-01 12:00  </td><td align="right">  - </td><td>&nbsp;</td></tr>
        <tr><td><a href="file1.txt">file1.txt</a></td><td align="right">2024-01-01 12:00  </td><td align="right">1024</td><td>&nbsp;</td></tr>
        <tr><td><a href="file2.pdf">file2.pdf</a></td><td align="right">2024-01-01 12:00  </td><td align="right">2048</td><td>&nbsp;</td></tr>
        <tr><th colspan="4"><hr></th></tr>
    </table>
    </body>
    </html>
    """


@pytest.fixture
def mock_session():
    """Mock aiohttp ClientSession for testing."""
    session = Mock()
    return session


@pytest.fixture
def base_url():
    """Base URL for testing."""
    return "https://example.com/files/"


@pytest.fixture
def normalized_base_url():
    """Normalized base URL for testing."""
    return "https://example.com/files/"