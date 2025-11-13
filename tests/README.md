# Tests for autoindex-dl

This directory contains fast unit tests for the autoindex-dl project.

## Test Structure

- `conftest.py` - Shared test fixtures and configuration
- `test_fast.py` - Fast unit tests for core functionality (both async and aria2 modules)
- `test_package.py` - Tests for package imports, entry points, and module structure
- `test_aria2_cli.py` - Additional tests for aria2 CLI utility functions
- `test_async_cli.py` - Additional tests for async CLI utility functions (some may be slow)

## Running Tests

### Install Dependencies

```bash
# Install package with test dependencies
pip install -e ".[test]"

# Or install development dependencies
pip install -r requirements-dev.txt
```

### Run Fast Tests (< 1 second)

```bash
# Run only the fast tests
pytest tests/test_fast.py tests/test_package.py -v

# Run fast tests with specific aria2 tests
pytest tests/test_fast.py tests/test_package.py tests/test_aria2_cli.py::TestUrlUtilities -v
```

### Run All Tests

```bash
# Basic test run (may be slow due to some integration tests)
pytest

# With coverage
pytest --cov=autoindex_dl --cov-report=html --cov-report=term

# Verbose output
pytest -v
```

### Using Make

```bash
# Run tests
make test

# Run tests with coverage
make test-cov

# Run all checks (lint + test)
make check
```

## Test Coverage

The fast test suite provides coverage for:

- ✅ URL parsing and normalization (both async and aria2)
- ✅ HTML parsing and link extraction
- ✅ File path utilities
- ✅ Statistics tracking
- ✅ Linux device detection and concurrency
- ✅ Human-readable formatting
- ✅ Error handling and edge cases
- ✅ Package imports and exports
- ✅ Command line argument parsing basics

## Performance

The optimized test suite runs 36 tests in under 0.3 seconds:
- `test_fast.py`: 16 tests covering core functionality
- `test_package.py`: 15 tests covering package structure
- Selected `test_aria2_cli.py` tests: 5 additional utility tests

## Notes

- Some tests in `test_async_cli.py` and `test_aria2_cli.py` may be slower due to file I/O or mocking complexity
- Integration tests requiring network calls or subprocess execution have been simplified or removed for speed
- The test suite prioritizes speed while maintaining good coverage of core functionality