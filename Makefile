# =============================================================================
# AI Stock App — Developer Makefile
# =============================================================================
# Usage: make <target>
#
# Run `make` or `make help` to see all available targets.
# All backend commands use `uv run` so they work inside the uv-managed venv
# without needing to activate it manually.
# =============================================================================

# Coloured output helpers — degrade gracefully if the terminal doesn't support it
BOLD   := $(shell tput bold   2>/dev/null || echo "")
CYAN   := $(shell tput setaf 6 2>/dev/null || echo "")
GREEN  := $(shell tput setaf 2 2>/dev/null || echo "")
YELLOW := $(shell tput setaf 3 2>/dev/null || echo "")
RED    := $(shell tput setaf 1 2>/dev/null || echo "")
RESET  := $(shell tput sgr0   2>/dev/null || echo "")

# =============================================================================
# Default target — show help
# =============================================================================

.DEFAULT_GOAL := help

.PHONY: help
help: ## Show this help message
	@echo ""
	@echo "$(BOLD)AI Stock App$(RESET) — available targets:"
	@echo ""
	@awk 'BEGIN {FS = ":.*##"} \
		/^[a-zA-Z_-]+:.*##/ { \
			printf "  $(CYAN)%-22s$(RESET) %s\n", $$1, $$2 \
		} \
		/^##@/ { \
			printf "\n$(BOLD)%s$(RESET)\n", substr($$0, 5) \
		}' $(MAKEFILE_LIST)
	@echo ""

# =============================================================================
##@ Setup
# =============================================================================

.PHONY: install
install: install-backend install-frontend ## Install all dependencies (backend + frontend)

.PHONY: install-backend
install-backend: ## Install Python deps with uv (creates .venv automatically)
	@echo "$(CYAN)▶ Installing backend dependencies with uv...$(RESET)"
	cd backend && uv sync
	@echo "$(GREEN)✔ Backend dependencies installed$(RESET)"

.PHONY: install-frontend
install-frontend: ## Install Node deps with npm
	@echo "$(CYAN)▶ Installing frontend dependencies...$(RESET)"
	cd frontend && npm install
	@echo "$(GREEN)✔ Frontend dependencies installed$(RESET)"

.PHONY: setup
setup: install copy-env ## Full first-time setup: install deps + create .env from example
	@echo ""
	@echo "$(GREEN)$(BOLD)✔ Setup complete!$(RESET)"
	@echo ""
	@echo "  Next steps:"
	@echo "  $(YELLOW)1.$(RESET) Edit $(BOLD)backend/.env$(RESET) and fill in your API keys"
	@echo "  $(YELLOW)2.$(RESET) Run $(BOLD)make migrate$(RESET) to create the database tables"
	@echo "  $(YELLOW)3.$(RESET) Run $(BOLD)make dev$(RESET) to start the app"
	@echo ""

.PHONY: copy-env
copy-env: ## Copy .env.example → backend/.env (skips if .env already exists)
	@if [ -f backend/.env ]; then \
		echo "$(YELLOW)⚠ backend/.env already exists — skipping$(RESET)"; \
	else \
		cp .env.example backend/.env; \
		echo "$(GREEN)✔ Created backend/.env from .env.example$(RESET)"; \
		echo "$(YELLOW)  → Open backend/.env and fill in your credentials$(RESET)"; \
	fi

# =============================================================================
##@ Development
# =============================================================================

.PHONY: dev
dev: ## Start backend + frontend dev servers (requires two terminals — see dev-backend / dev-frontend)
	@echo "$(YELLOW)⚠ Run each server in its own terminal:$(RESET)"
	@echo "  $(BOLD)make dev-backend$(RESET)   — FastAPI on http://localhost:8000"
	@echo "  $(BOLD)make dev-frontend$(RESET)  — Vite on  http://localhost:5173"

.PHONY: dev-backend
dev-backend: ## Start the FastAPI backend with hot-reload (port 8000)
	@echo "$(CYAN)▶ Starting backend on http://localhost:8000 ...$(RESET)"
	@echo "$(YELLOW)  API docs: http://localhost:8000/docs$(RESET)"
	cd backend && uv run uvicorn app.main:app --reload --port 8000

.PHONY: dev-frontend
dev-frontend: ## Start the Vite frontend dev server (port 5173)
	@echo "$(CYAN)▶ Starting frontend on http://localhost:5173 ...$(RESET)"
	cd frontend && npm run dev

# =============================================================================
##@ Database
# =============================================================================

.PHONY: migrate
migrate: ## Run pending Alembic migrations (applies to DATABASE_URL in backend/.env)
	@echo "$(CYAN)▶ Running database migrations...$(RESET)"
	cd backend && uv run alembic upgrade head
	@echo "$(GREEN)✔ Migrations complete$(RESET)"

.PHONY: migration
migration: ## Create a new migration — usage: make migration MSG="add foo table"
	@if [ -z "$(MSG)" ]; then \
		echo "$(RED)✖ Missing MSG. Usage: make migration MSG=\"describe your change\"$(RESET)"; \
		exit 1; \
	fi
	@echo "$(CYAN)▶ Creating migration: $(MSG)$(RESET)"
	cd backend && uv run alembic revision --autogenerate -m "$(MSG)"
	@echo "$(GREEN)✔ Migration file created in backend/alembic/versions/$(RESET)"

.PHONY: migrate-down
migrate-down: ## Roll back the last migration (one step)
	@echo "$(YELLOW)▶ Rolling back last migration...$(RESET)"
	cd backend && uv run alembic downgrade -1
	@echo "$(GREEN)✔ Rolled back$(RESET)"

# =============================================================================
##@ Testing
# =============================================================================

.PHONY: test
test: test-backend test-frontend ## Run all tests (backend + frontend)

.PHONY: test-backend
test-backend: ## Run backend pytest suite
	@echo "$(CYAN)▶ Running backend tests...$(RESET)"
	# DATABASE_URL and ANTHROPIC_API_KEY must be set; using SQLite in-memory for tests
	cd backend && DATABASE_URL="sqlite+aiosqlite://" ANTHROPIC_API_KEY="test" uv run pytest tests/ -v
	@echo "$(GREEN)✔ Backend tests passed$(RESET)"

.PHONY: test-frontend
test-frontend: ## Run frontend vitest suite
	@echo "$(CYAN)▶ Running frontend tests...$(RESET)"
	cd frontend && npx vitest run
	@echo "$(GREEN)✔ Frontend tests passed$(RESET)"

.PHONY: test-watch
test-watch: ## Run frontend tests in watch mode (re-runs on file change)
	cd frontend && npx vitest

# =============================================================================
##@ Linting & Formatting
# =============================================================================

.PHONY: lint
lint: lint-backend lint-frontend ## Lint both backend and frontend

.PHONY: lint-backend
lint-backend: ## Run ruff linter on the backend
	@echo "$(CYAN)▶ Linting backend with ruff...$(RESET)"
	cd backend && uv run ruff check .
	@echo "$(GREEN)✔ Backend lint passed$(RESET)"

.PHONY: lint-frontend
lint-frontend: ## Run ESLint on the frontend
	@echo "$(CYAN)▶ Linting frontend with ESLint...$(RESET)"
	cd frontend && npm run lint
	@echo "$(GREEN)✔ Frontend lint passed$(RESET)"

.PHONY: lint-fix
lint-fix: ## Auto-fix all fixable lint issues (backend + frontend)
	@echo "$(CYAN)▶ Auto-fixing backend lint issues...$(RESET)"
	cd backend && uv run ruff check . --fix
	@echo "$(CYAN)▶ Auto-fixing frontend lint issues...$(RESET)"
	cd frontend && npm run lint -- --fix
	@echo "$(GREEN)✔ Lint fixes applied$(RESET)"

.PHONY: format
format: ## Format backend Python code with ruff
	@echo "$(CYAN)▶ Formatting backend with ruff...$(RESET)"
	cd backend && uv run ruff format .
	@echo "$(GREEN)✔ Format complete$(RESET)"

# =============================================================================
##@ Building
# =============================================================================

.PHONY: build
build: build-frontend ## Build the frontend for production
	@echo "$(GREEN)✔ Build complete — output in frontend/dist/$(RESET)"

.PHONY: build-frontend
build-frontend: ## Build the React frontend (runs tsc + vite build)
	@echo "$(CYAN)▶ Building frontend for production...$(RESET)"
	cd frontend && npm run build

# =============================================================================
##@ AI Jobs (manual triggers)
# =============================================================================

.PHONY: run-morning
run-morning: ## Manually trigger the morning AI pick generation
	@echo "$(CYAN)▶ Triggering morning AI run...$(RESET)"
	@echo "$(YELLOW)  This calls the backend API — make sure dev-backend is running$(RESET)"
	curl -s -X POST "http://localhost:8000/api/recommendations/run?type=morning" | python3 -m json.tool
	@echo ""

.PHONY: run-evening
run-evening: ## Manually trigger the evening portfolio signal generation
	@echo "$(CYAN)▶ Triggering evening AI run...$(RESET)"
	@echo "$(YELLOW)  This calls the backend API — make sure dev-backend is running$(RESET)"
	curl -s -X POST "http://localhost:8000/api/recommendations/run?type=evening" | python3 -m json.tool
	@echo ""

# =============================================================================
##@ Utilities
# =============================================================================

.PHONY: clean
clean: ## Remove build artifacts, caches, and generated files
	@echo "$(CYAN)▶ Cleaning build artifacts...$(RESET)"
	rm -rf frontend/dist
	find . -type d -name "__pycache__" -not -path "*/node_modules/*" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@echo "$(GREEN)✔ Clean complete$(RESET)"

.PHONY: check
check: lint test ## Run lint + tests (useful as a pre-commit sanity check)
	@echo ""
	@echo "$(GREEN)$(BOLD)✔ All checks passed!$(RESET)"
