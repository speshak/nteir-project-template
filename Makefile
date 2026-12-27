.PHONY: help install install-base install-dev build start dev dev-postgres clean test test-cov setup-python lint typecheck format frontend-install frontend-dev frontend-build frontend-lint frontend-clean frontend-test frontend-test-cov check-uv quickstart

# Detect if we're using uv
UV := $(shell command -v uv 2> /dev/null)
PYENV := $(shell command -v pyenv 2> /dev/null)
PYTHON_VERSION := $(shell cat .python-version)

# Ports (override to run multiple instances, e.g. make dev PORT=5001 FRONTEND_PORT=5274)
# Defaults are deconflicted from other projects (e.g. attic uses 5432/6379/8180)
PORT ?= 5000
FRONTEND_PORT ?= 5173
POSTGRES_PORT ?= 15432

# Check if uv is installed (reusable target)
check-uv:
ifndef UV
	@echo "⚠ uv not found. Please install uv:"
	@echo "  curl -LsSf https://astral.sh/uv/install.sh | sh"
	@echo "  or"
	@echo "  brew install uv  (on macOS)"
	@exit 1
endif

# Default target - show help
help:
	@echo "Setup Commands:"
	@echo "  make setup-python     - Install Python $(PYTHON_VERSION) with pyenv (if available)"
	@echo "  make install          - Install base Python dependencies (with uv)"
	@echo "  make install-dev      - Install development dependencies (pytest, ruff)"
	@echo ""
	@echo "Build Commands:"
	@echo "  make build           - Build complete application (backend + frontend)"
	@echo ""
	@echo "Frontend Commands:"
	@echo "  make frontend-install - Install frontend dependencies (pnpm/npm)"
	@echo "  make frontend-dev     - Start frontend development server (port 5173)"
	@echo "  make frontend-build   - Build frontend for production"
	@echo "  make frontend-lint    - Lint frontend code with ESLint"
	@echo "  make frontend-clean   - Clean frontend build artifacts"
	@echo "  make frontend-test    - Run the frontend tests"
	@echo "  make frontend-test-cov - Run the frontend tests with coverage"
	@echo ""
	@echo "Run Commands:"
	@echo "  make start           - Start production server (builds frontend first)"
	@echo "  make dev             - Start development mode (separate frontend/backend)"
	@echo "  make dev-postgres    - Start dev mode with Postgres (via Docker)"
	@echo ""
	@echo "Utility Commands:"
	@echo "  make test            - Run all tests with pytest"
	@echo "  make test-cov        - Run tests with coverage report"
	@echo "  make lint            - Run ruff to check code quality"
	@echo "  make typecheck       - Run ty to check Python type hints"
	@echo "  make format          - Format code with ruff"
	@echo "  make clean           - Clean up generated files and cache"

# Setup Python with pyenv
setup-python:
ifdef PYENV
	@echo "Setting up Python $(PYTHON_VERSION) with pyenv..."
	pyenv install -s $(PYTHON_VERSION)
	@echo "✓ Python $(PYTHON_VERSION) installed"
	@echo "Note: .python-version file will automatically select this version"
else
	@echo "⚠ pyenv not found. Install it first:"
	@echo "  macOS: brew install pyenv"
	@echo "  Linux: curl https://pyenv.run | bash"
	@exit 1
endif

# Install base Python dependencies
install-base: check-uv
	@echo "Installing base Python dependencies with uv..."
	uv sync
	@echo "✓ Base dependencies installed"
	@echo "To activate the environment, run: source .venv/bin/activate"

install: install-base

# Install development dependencies (for testing and linting)
install-dev: check-uv
	@echo "Installing development dependencies with uv..."
	uv sync --extra dev
	@echo "✓ Development dependencies installed (pytest, ruff)"

# Build complete application (backend + frontend for production)
build: frontend-build
	@echo ""
	@echo "======================================"
	@echo "Build Complete!"
	@echo "======================================"
	@echo ""
	@echo "Application is ready for production deployment."
	@echo "Backend dependencies: ✓"
	@echo "Frontend production build: ✓"
	@echo ""
	@echo "Run 'make start' to launch the production server."

# Start the web server (production mode)
start: check-uv frontend-build
	@echo "Starting Template web server (production mode)..."
	@echo "Server will be available at: http://127.0.0.1:5000"
	@echo "Serving optimized React frontend from: client/dist/"
	@echo "Press Ctrl+C to stop"
	@echo ""
	uv run gunicorn --config gunicorn.conf.py server:app

# Start in development mode (with auto-reload)
dev: check-uv
	@echo "======================================"
	@echo "Starting Development Mode - Backend"
	@echo "======================================"
	@echo ""
	@echo "Running database migrations..."
	@FLASK_APP=server uv run flask db upgrade
	@echo ""
	@echo "Backend server starting at: http://127.0.0.1:$(PORT)"
	@echo "Auto-reload enabled - Python changes will restart the server"
	@echo ""
	@echo "For full development setup, also run in a separate terminal:"
	@echo "  make frontend-dev"
	@echo ""
	@echo "This will start the frontend dev server with:"
	@echo "  • Hot Module Replacement (HMR)"
	@echo "  • Fast refresh for React components"
	@echo "  • Proxying API requests to backend"
	@echo ""
	@echo "Press Ctrl+C to stop"
	@echo ""
	FLASK_RUN_PORT=$(PORT) FLASK_ENV=development FLASK_DEBUG=1 FLASK_APP=server uv run flask run

# Start in development mode with Postgres (via Docker)
dev-postgres: check-uv
	@echo "======================================"
	@echo "Starting Development Mode with Docker Compose"
	@echo "======================================"
	@echo ""
	@command -v docker >/dev/null 2>&1 || { echo "⚠ Docker not found. Please install Docker first."; exit 1; }
	@echo "Building and starting all containers (web, postgres)..."
	GIT_VERSION=$$(git describe --tags 2>/dev/null || echo "unknown") \
	WEB_PORT=$(PORT) POSTGRES_PORT=$(POSTGRES_PORT) \
	docker compose --progress plain -f docker-compose.dev.yml up --build -d
	@echo ""
	@echo "✓ All containers started"
	@echo ""
	@echo "Services running:"
	@echo "  Web application: http://localhost:$(PORT)"
	@echo "  PostgreSQL: localhost:$(POSTGRES_PORT)"
	@echo ""
	@echo "View logs with:"
	@echo "  docker compose -f docker-compose.dev.yml logs -f [web|postgres]"
	@echo ""
	@echo "Stop all services:"
	@echo "  docker compose -f docker-compose.dev.yml down"

# Run tests with pytest
test: check-uv
	@echo "Running tests with pytest..."
	@uv run python -c "import pytest" 2>/dev/null || (echo "⚠ pytest not found. Installing dev dependencies..." && uv sync --all-extras)
	uv run pytest server/tests/ -v --random-order

# Run tests with coverage report
test-cov: check-uv
	@echo "Running tests with coverage..."
	@uv run python -c "import pytest" 2>/dev/null || (echo "⚠ pytest not found. Installing dev dependencies..." && uv sync --all-extras)
	PYTHONWARNINGS="ignore::ResourceWarning" uv run pytest server/tests/ --cov=server --cov-report=term-missing --cov-report=html --random-order
	@echo ""
	@echo "Coverage report generated in htmlcov/index.html"

# Clean up generated files
clean:
	@echo "Cleaning up..."
	@rm -rf __pycache__/
	@rm -rf *.pyc
	@rm -rf .pytest_cache/
	@rm -rf htmlcov/ junit.xml coverage.xml
	@echo "✓ Cleaned Python cache and temporary files"

# Quick start target for new users
quickstart: install start

check: format lint typecheck

# Code quality checks
lint: check-uv
	@echo "Running ruff..."
	uv run ruff check .
	@echo "✓ Code quality check passed"

# Type checking
typecheck: check-uv
	@echo "Running type checker..."
	uv run ty check server --output-format concise
	@echo "✓ Type check passed"

# Format code with ruff
format: check-uv
	@echo "Formatting code with ruff..."
	uv run ruff format .
	@echo "✓ Code formatted"

# Frontend targets
# Detect package manager (prefer pnpm if available)
PNPM := $(shell command -v pnpm 2> /dev/null)
NPM := $(shell command -v npm 2> /dev/null)

# Install frontend dependencies
frontend-install:
	@echo "Installing frontend dependencies..."
	@cd client && \
	if [ -n "$(PNPM)" ]; then \
		echo "Using pnpm..."; \
		pnpm install; \
	elif [ -n "$(NPM)" ]; then \
		echo "Using npm..."; \
		npm install; \
	else \
		echo "⚠ Neither pnpm nor npm found. Install Node.js first:"; \
		echo "  macOS: brew install node"; \
		exit 1; \
	fi
	@echo "✓ Frontend dependencies installed"

# Start frontend development server
frontend-dev:
	@echo "Starting frontend development server..."
	@echo "Frontend will be available at: http://127.0.0.1:$(FRONTEND_PORT)"
	@echo "Proxying API requests to backend at: http://127.0.0.1:$(PORT)"
	@echo "Press Ctrl+C to stop"
	@echo ""
	@cd client && \
	if [ -n "$(PNPM)" ]; then \
		VITE_PORT=$(FRONTEND_PORT) VITE_API_URL=http://localhost:$(PORT) pnpm dev; \
	elif [ -n "$(NPM)" ]; then \
		VITE_PORT=$(FRONTEND_PORT) VITE_API_URL=http://localhost:$(PORT) npm run dev; \
	else \
		echo "⚠ Neither pnpm nor npm found"; \
		exit 1; \
	fi

# Build frontend for production
frontend-build:
	@echo "Building frontend for production..."
	@cd client && \
	if [ -n "$(PNPM)" ]; then \
		pnpm build; \
	elif [ -n "$(NPM)" ]; then \
		npm run build; \
	else \
		echo "⚠ Neither pnpm nor npm found"; \
		exit 1; \
	fi
	@echo "✓ Frontend built successfully"
	@echo "Production build available in: client/dist/"

# Test frontend
frontend-test:
	@echo "Testing frontend..."
	@cd client && \
	if [ -n "$(PNPM)" ]; then \
		pnpm test; \
	elif [ -n "$(NPM)" ]; then \
		npm run test; \
	else \
		echo "⚠ Neither pnpm nor npm found"; \
		exit 1; \
	fi

# Test frontend with coverage report
frontend-test-cov:
	@echo "Testing frontend..."
	@cd client && \
	if [ -n "$(PNPM)" ]; then \
		pnpm test:coverage; \
	elif [ -n "$(NPM)" ]; then \
		npm run test:coverage; \
	else \
		echo "⚠ Neither pnpm nor npm found"; \
		exit 1; \
	fi

# Lint frontend code
frontend-lint:
	@echo "Linting frontend code with ESLint..."
	@cd client && \
	if [ -n "$(PNPM)" ]; then \
		pnpm lint; \
	elif [ -n "$(NPM)" ]; then \
		npm run lint; \
	else \
		echo "⚠ Neither pnpm nor npm found"; \
		exit 1; \
	fi
	@echo "✓ Frontend lint check passed"

# Clean frontend build artifacts
frontend-clean:
	@echo "Cleaning frontend build artifacts..."
	@rm -rf client/dist/
	@rm -rf client/node_modules/.vite/
	@echo "✓ Frontend build artifacts cleaned"
