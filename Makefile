PYTHON ?= python

.PHONY: help install infra temporal temporal-show bootstrap-db migrate seed-test test api

help:
	@echo "make install        - установить зависимости в активное окружение"
	@echo "make infra          - поднять postgres (pgvector image)"
	@echo "make temporal       - поднять temporal server + UI"
	@echo "make bootstrap-db   - создать роль mortgage_app"
	@echo "make migrate        - применить миграции Alembic"
	@echo "make seed-test      - вставить 5 тестовых кредитов"
	@echo "make test           - миграции + сиды + pytest"
	@echo "make api            - FastAPI на :8000"

install:
	$(PYTHON) -m pip install -e ".[dev]"

infra:
	docker compose up -d

temporal:
	docker compose --profile temporal up -d

temporal-show:
	docker compose exec temporal-admin-tools temporal workflow show --workflow-id $(ID)

bootstrap-db:
	$(PYTHON) -m app.scripts.bootstrap_db

migrate: bootstrap-db
	$(PYTHON) -m alembic upgrade head

seed-test:
	$(PYTHON) -m app.seeds.test_loans

test: migrate seed-test
	$(PYTHON) -m pytest

api:
	$(PYTHON) -m uvicorn app.main:app --reload --port 8000
