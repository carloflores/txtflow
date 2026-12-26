PYTHON ?= python3.12
API_DIR := apps/api
API_VENV := $(API_DIR)/.venv
API_PY := $(API_VENV)/bin/python
API_PIP := $(API_VENV)/bin/pip
SITE_DIR := apps/site
WEB_DIR := apps/web

.PHONY: help api-install api-migrate api-test api-lint api-run db-up db-down \
	web-install web-dev web-build site-install site-dev site-build selfhost-up selfhost-down

help:
	@grep -E '^[a-zA-Z_-]+:' Makefile | sed 's/:.*//' | sort

$(API_VENV):
	$(PYTHON) -m venv $(API_VENV)

api-install: $(API_VENV)
	$(API_PIP) install --upgrade pip
	$(API_PIP) install -e "$(API_DIR)[dev]"

api-migrate:
	cd $(API_DIR) && .venv/bin/alembic upgrade head

api-test:
	cd $(API_DIR) && .venv/bin/pytest

api-lint:
	cd $(API_DIR) && .venv/bin/ruff check app tests && .venv/bin/ruff format --check app tests migrations

api-run:
	cd $(API_DIR) && .venv/bin/uvicorn app.main:app --reload --port 8000

db-up:
	docker compose -f deploy/docker-compose.dev.yml up -d db

db-down:
	docker compose -f deploy/docker-compose.dev.yml down

web-install:
	cd $(WEB_DIR) && npm install

web-dev:
	cd $(WEB_DIR) && npm run dev

web-build:
	cd $(WEB_DIR) && npm run build

site-install:
	cd $(SITE_DIR) && npm install

site-dev:
	cd $(SITE_DIR) && npm run dev

site-build:
	cd $(SITE_DIR) && npm run build

selfhost-up:
	cd deploy/selfhost && docker compose up -d --build

selfhost-down:
	cd deploy/selfhost && docker compose down
