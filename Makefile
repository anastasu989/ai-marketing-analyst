.DEFAULT_GOAL := help
COMPOSE := docker compose -f docker/compose.dev.yaml

.PHONY: help install lint format types imports test check dev up down logs \
        migrate migrate-down revision \
        run-api run-worker run-scheduler run-telegram

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: ## Install runtime + dev dependencies (editable)
	pip install -e ".[dev]"

lint: ## Ruff lint
	ruff check .

format: ## Ruff auto-format
	ruff format .

types: ## mypy static type check
	mypy

imports: ## import-linter architecture boundary check (cross-platform)
	python scripts/lint_imports.py

test: ## Run tests with coverage
	pytest

migrate: ## Apply DB migrations (alembic upgrade head)
	python scripts/alembic_cli.py upgrade head

migrate-down: ## Roll back the last migration
	python scripts/alembic_cli.py downgrade -1

revision: ## Create a new migration (usage: make revision m="add tenant table")
	python scripts/alembic_cli.py revision --autogenerate -m "$(m)"

check: lint types imports test ## Run all quality gates (as CI does)

dev: up ## Alias for `up`

up: ## Start the full local environment (app + postgres + redis + minio)
	$(COMPOSE) up --build -d

down: ## Stop the local environment
	$(COMPOSE) down

logs: ## Tail logs of the local environment
	$(COMPOSE) logs -f

run-api: ## Run the API process locally (no docker)
	uvicorn app.main_api:app --reload

run-worker: ## Run the worker process locally
	python -m app.main_worker

run-scheduler: ## Run the scheduler process locally
	python -m app.main_scheduler

run-telegram: ## Run the telegram process locally
	python -m app.main_telegram
