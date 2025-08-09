.PHONY: help build up down logs clean test

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

build: ## Build all Docker images
	docker-compose build

up: ## Start all services
	docker-compose up -d

down: ## Stop all services
	docker-compose down

logs: ## Show logs for all services
	docker-compose logs -f

clean: ## Clean up Docker resources
	docker-compose down -v
	docker system prune -f

test-backend: ## Run backend tests
	docker-compose exec api-gateway pytest

test-frontend: ## Run frontend tests
	docker-compose exec frontend npm test

dev: ## Start development environment
	docker-compose up

prod: ## Start production environment
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

migrate: ## Run database migrations
	docker-compose exec api-gateway alembic upgrade head

seed: ## Seed database with sample data
	docker-compose exec postgres psql -U dataproc_user -d dataproc_db -f /docker-entrypoint-initdb.d/init.sql
