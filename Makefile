.PHONY: help install dev-setup start stop restart logs clean test

help:
	@echo "Title Chain Automation System - Development Commands"
	@echo ""
	@echo "Available commands:"
	@echo "  make install      - Install Python dependencies"
	@echo "  make dev-setup    - Setup development environment"
	@echo "  make start        - Start all Docker services"
	@echo "  make stop         - Stop all Docker services"
	@echo "  make restart      - Restart all Docker services"
	@echo "  make logs         - View Docker service logs"
	@echo "  make clean        - Clean up containers and volumes"
	@echo "  make test         - Run tests"
	@echo "  make run          - Run the application"

install:
	pip install -r requirements.txt

dev-setup:
	cp .env.example .env
	@echo "Environment file created. Please edit .env with your configuration."

start:
	docker-compose up -d
	@echo "Services started. Waiting for health checks..."
	@sleep 5
	docker-compose ps

stop:
	docker-compose stop

restart:
	docker-compose restart

logs:
	docker-compose logs -f

clean:
	docker-compose down -v
	@echo "All containers and volumes removed"

test:
	pytest --cov=src --cov-report=term-missing

run:
	python -m src.main
