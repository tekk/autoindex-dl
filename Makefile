# Makefile for autoindex-dl development

.PHONY: help install install-dev test test-cov lint format clean build upload docs

help:
	@echo "Available commands:"
	@echo "  install      Install package"
	@echo "  install-dev  Install package with development dependencies"
	@echo "  test         Run tests"
	@echo "  test-cov     Run tests with coverage report"
	@echo "  lint         Run linting checks"
	@echo "  format       Format code"
	@echo "  clean        Clean build artifacts"
	@echo "  build        Build package"
	@echo "  docs         Build documentation"

install:
	pip install -e .

install-dev:
	pip install -e ".[test]"
	pip install -r requirements-dev.txt

test:
	pytest

test-cov:
	pytest --cov=autoindex_dl --cov-report=html --cov-report=term

lint:
	ruff check .
	mypy autoindex_dl/

format:
	black .
	ruff format .

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build: clean
	python -m build

docs:
	cd docs && make html

# Run all checks before committing
check: lint test

# Prepare for release
release: clean format lint test build