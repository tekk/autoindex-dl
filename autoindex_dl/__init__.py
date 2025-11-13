"""High-level entry points for autoindex_dl."""

from .async_cli import main as run_async_cli
from .aria2_cli import main as run_aria2_cli

__all__ = ["run_async_cli", "run_aria2_cli"]

__version__ = "0.1.0"
