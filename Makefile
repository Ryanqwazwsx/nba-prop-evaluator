.PHONY: install run train test benchmark clean docker-build docker-up docker-down format lint pre-commit

# Variables
PYTHON := python3
VENV := .venv
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/pytest
BLACK := $(VENV)/bin/black
ISORT := $(VENV)/bin/isort
RUFF := $(VENV)/bin/ruff

# Default target
.DEFAULT_GOAL := help

help: ## Show this help message
	@echo "NBA Prop Prediction Engine - Makefile Commands"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies and setup environment
	@echo "📦 Installing dependencies..."
	$(PYTHON) -m venv $(VENV) || true
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "📦 Installing nba-api (with --no-deps to bypass numpy constraint)..."
	@$(PIP) install nba-api==1.2.1 --no-deps || echo "⚠️  nba-api installation failed - may need manual installation"
	@echo "✅ Installation complete"

run: ## Run the FastAPI server
	@echo "🚀 Starting server..."
	$(VENV)/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

train: ## Train prediction models
	@echo "🧠 Training models..."
	$(VENV)/bin/python scripts/train_models.py

test: ## Run pytest test suite
	@echo "🧪 Running tests..."
	$(PYTEST) tests/ -v --cov=app --cov-report=html --cov-report=term

benchmark: ## Run performance benchmarks
	@echo "⚡ Running benchmarks..."
	$(PYTEST) tests/benchmarks/ -v --benchmark-only

format: ## Format code with black and isort
	@echo "🎨 Formatting code..."
	$(BLACK) app/ tests/ scripts/
	$(ISORT) app/ tests/ scripts/

lint: ## Lint code with ruff
	@echo "🔍 Linting code..."
	$(RUFF) check app/ tests/ scripts/
	$(RUFF) format --check app/ tests/ scripts/

pre-commit: ## Run pre-commit hooks
	@echo "🔒 Running pre-commit hooks..."
	$(VENV)/bin/pre-commit run --all-files

clean: ## Clean cache and temporary files
	@echo "🧹 Cleaning..."
	find . -type d -name "__pycache__" -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -r {} + 2>/dev/null || true
	rm -rf .pytest_cache .coverage htmlcov .ruff_cache
	@echo "✅ Clean complete"

docker-build: ## Build Docker image
	@echo "🐳 Building Docker image..."
	docker-compose build

docker-up: ## Start Docker containers
	@echo "🐳 Starting Docker containers..."
	docker-compose up -d

docker-down: ## Stop Docker containers
	@echo "🐳 Stopping Docker containers..."
	docker-compose down

docker-logs: ## View Docker logs
	docker-compose logs -f

# Development shortcuts
dev: install format lint test ## Full development setup
	@echo "✅ Development environment ready"

all: clean install format lint test ## Clean, install, format, lint, and test

