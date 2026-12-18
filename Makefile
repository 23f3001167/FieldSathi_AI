# FieldSathi AI developer commands. Docker is the default runtime.

COMPOSE ?= docker compose

.PHONY: help init config pull build up down restart ps logs shell migrate seed \
	test test-docker test-native doctor native-backend native-frontend archive reset

help:
	@echo "FieldSathi AI commands: make init up down logs test doctor"
	@echo "Run 'make help' targets from the README command reference."

init:
	powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup.ps1 -Docker

config:
	$(COMPOSE) config --quiet

pull:
	$(COMPOSE) pull postgres

build:
	$(COMPOSE) build backend frontend

up: init
	$(COMPOSE) up --build -d --wait --wait-timeout 120
	$(COMPOSE) ps

down:
	$(COMPOSE) down

restart: down up

ps:
	$(COMPOSE) ps -a

logs:
	$(COMPOSE) logs -f --tail=100

shell:
	$(COMPOSE) exec backend sh

migrate:
	$(COMPOSE) run --rm migrate

seed:
	$(COMPOSE) run --rm -e DEMO=true migrate

test: test-native test-docker

test-docker: build
	$(COMPOSE) run --rm backend python -m pytest -q -s backend/tests

test-native:
	powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test.ps1

doctor:
	powershell -NoProfile -ExecutionPolicy Bypass -File scripts/doctor.ps1

native-backend:
	powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start.ps1

native-frontend:
	powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start.ps1 web

archive:
	git archive --prefix=FieldSathi_AI/ --format=zip --output=var/FieldSathi_AI.zip HEAD

reset:
	$(COMPOSE) down -v
