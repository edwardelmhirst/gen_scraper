.PHONY: help install install-dev clean run test lint format setup env check venv activate

# Variables
VENV = venv
PYTHON = $(VENV)/bin/python
PIP = $(VENV)/bin/pip

# Default target
help:
	@echo "Available commands:"
	@echo "  make setup       - Complete initial setup (venv, install, env file)"
	@echo "  make venv        - Create virtual environment"
	@echo "  make install     - Install production dependencies (creates venv if needed)"
	@echo "  make install-dev - Install development dependencies (creates venv if needed)"
	@echo "  make run         - Run the scraper CLI (creates venv if needed)"
	@echo "  make test        - Run tests"
	@echo "  make lint        - Run linting checks"
	@echo "  make format      - Format code with black"
	@echo "  make clean       - Clean up cache and temporary files"
	@echo "  make env         - Create .env file from template"
	@echo "  make check       - Run all checks (lint, type, test)"

# Create virtual environment
venv:
	@if [ ! -d "$(VENV)" ]; then \
		echo "Creating virtual environment..."; \
		python3 -m venv $(VENV); \
		echo "✅ Virtual environment created"; \
	else \
		echo "Virtual environment already exists"; \
	fi

# Setup virtual environment and install dependencies
setup: clean venv env
	@echo "Setting up project..."
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -e ".[dev]"
	@echo "✅ Dependencies installed"
	@echo "\n✅ Setup complete! Activate venv with: source venv/bin/activate"
	@echo "Then run: make run"

# Install production dependencies
install: venv
	@echo "Installing production dependencies..."
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -e .
	@echo "✅ Production dependencies installed"

# Install development dependencies
install-dev: venv
	@echo "Installing development dependencies..."
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -e ".[dev]"
	@echo "✅ Development dependencies installed"

# Run the scraper
run: venv
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found! Run 'make env' first"; \
		exit 1; \
	fi
	@if [ -z "$$($(PIP) list | grep langchain)" ]; then \
		echo "📦 Dependencies not installed. Installing..."; \
		$(MAKE) install; \
	fi
	$(PYTHON) packages/scraper/main.py

# Create .env from template
env:
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✅ .env file created from template"; \
		echo "⚠️  Please edit .env and add your API keys"; \
	else \
		echo ".env file already exists"; \
	fi

# Run tests
test: venv
	@echo "Running tests..."
	@if [ -z "$$($(PIP) list | grep pytest)" ]; then \
		echo "📦 Test dependencies not installed. Installing..."; \
		$(MAKE) install-dev; \
	fi
	$(PYTHON) -m pytest tests/ -v --cov=. --cov-report=term-missing

# Lint code
lint: venv
	@echo "Running linting checks..."
	@if [ -z "$$($(PIP) list | grep ruff)" ]; then \
		echo "📦 Dev dependencies not installed. Installing..."; \
		$(MAKE) install-dev; \
	fi
	$(PYTHON) -m ruff check .
	$(PYTHON) -m mypy packages/scraper/main.py --ignore-missing-imports

# Format code
format: venv
	@echo "Formatting code..."
	@if [ -z "$$($(PIP) list | grep black)" ]; then \
		echo "📦 Dev dependencies not installed. Installing..."; \
		$(MAKE) install-dev; \
	fi
	$(PYTHON) -m black .
	$(PYTHON) -m ruff check . --fix

# Run all checks
check: lint test
	@echo "✅ All checks passed!"

# Clean up
clean:
	@echo "Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	rm -rf venv 2>/dev/null || true
	@echo "✅ Cleanup complete"