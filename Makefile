IMAGE ?= shortenurl-app:dev

.PHONY: help lint test image scan up down
help: ## List the targets
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/'
lint: ## Check code style and common mistakes
	uv run ruff check
	uv run ruff format --check
test: ## Run the unit tests
	uv run pytest
image: ## Build the container image
	docker build -t $(IMAGE) .
scan: image ## Fail if the image has a fixable HIGH or CRITICAL vulnerability
	trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 $(IMAGE)
up: ## Run the app and Redis at http://localhost:8000
	docker compose up --build --detach
down: ## Stop the app and Redis
	docker compose down
