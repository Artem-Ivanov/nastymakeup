.PHONY: setup check backend-check frontend-check build up down logs deploy renew

setup:
	@test -f .env || cp .env.example .env

check: backend-check frontend-check

backend-check:
	cd backend && UV_CACHE_DIR=/tmp/nastymakeup-uv-cache uv run pytest
	cd backend && UV_CACHE_DIR=/tmp/nastymakeup-uv-cache uv run ruff check .
	cd backend && UV_CACHE_DIR=/tmp/nastymakeup-uv-cache uv run mypy app tests

frontend-check:
	cd frontend && npm run lint
	cd frontend && npm run format:check
	cd frontend && npm run build

build:
	docker compose build backend frontend

up:
	docker compose -f docker-compose.dev.yml up --build

down:
	docker compose -f docker-compose.dev.yml down

logs:
	docker compose -f docker-compose.dev.yml logs -f --tail=200

deploy:
	./deploy/deploy.sh

renew:
	./deploy/renew-certificates.sh
