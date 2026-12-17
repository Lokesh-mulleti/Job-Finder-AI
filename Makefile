.PHONY: help dev build up down logs test lint format clean

help:
	@echo "CareerAgent AI — Developer CLI"
	@echo "--------------------------------"
	@echo "make dev       - Run local backend with uvicorn"
	@echo "make build     - Build all Docker images"
	@echo "make up        - Start Docker Compose services (Postgres, Redis, Backend)"
	@echo "make down      - Stop and remove Docker Compose containers"
	@echo "make logs      - Tail Docker Compose logs"
	@echo "make test      - Run pytest test suite"
	@echo "make lint      - Run code linter (ruff)"
	@echo "make format    - Autoformat code with ruff"
	@echo "make clean     - Remove Python cache files and temp directories"

dev:
	cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

build:
	docker compose build

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

test:
	cd backend && pytest -v

lint:
	cd backend && ruff check .

format:
	cd backend && ruff format .

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
