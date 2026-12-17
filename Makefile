.PHONY: up down test logs lint build dev-image

COMPOSE ?= docker compose
DEV_IMAGE ?= llm-gateway-dev
# Tests/lint run in a python:3.12 container so host Python version doesn't matter.
RUN_DEV = docker run --rm -v $(CURDIR):/src -w /src $(DEV_IMAGE)

dev-image:
	docker build -q -f Dockerfile.dev -t $(DEV_IMAGE) .

build:
	$(COMPOSE) build

up:
	@test -f .env || cp .env.example .env
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down -v

logs:
	$(COMPOSE) logs -f --tail=100

# Unit tests per service (E2E lives in tests/e2e and is run separately in Phase 4).
test: dev-image
	$(RUN_DEV) sh -c "cd services/mock-llm && pytest -q -p no:cacheprovider"

lint: dev-image
	$(RUN_DEV) sh -c "ruff check --no-cache services tests && ruff format --no-cache --check services tests"
