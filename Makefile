.PHONY: env ai free-port start setup lint format test api mcp mcp-http seed ingest web web-serve web-test tokens compose-up compose-down

setup:
	uv sync
	uv run pre-commit install

# Create .env for real use (local AI, SQLite, generated secrets). Never overwrites one.
env:
	uv run python backend/scripts/create_env.py

# Start the local AI model (installs it on first use)
ai:
	@curl -sf http://localhost:11434/api/version >/dev/null || (nohup ollama serve >/dev/null 2>&1 & sleep 3)
	@m=$${OLLAMA_CHAT_MODEL:-gemma3:12b}; ollama show $$m >/dev/null 2>&1 || ollama pull $$m

# Everything for real use: settings, AI, database, both web apps, API (PORT=9000 to change port)
PORT ?= 8000
free-port:
	@uv run python backend/scripts/check_port.py $(PORT)

start: free-port env ai
	uv run alembic upgrade head
	$(MAKE) ingest web
	npm --prefix apps/dashboard ci
	npm --prefix apps/dashboard run build
	@echo "Borrowers: http://localhost:$(PORT)/app/   Staff: http://localhost:$(PORT)/admin"
	@echo "First run: create an administrator with 'uv run python -m app.provision_staff <name>'"
	uv run uvicorn app.main:app --port $(PORT)

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy backend/app mcp_server workflows federated

format:
	uv run ruff check --fix .
	uv run ruff format .

test:
	uv run pytest

api:
	uv run uvicorn app.main:app --reload --port 8000

mcp:
	uv run python -m mcp_server.server

mcp-http:
	uv run python -m mcp_server.server --transport http

seed:
	uv run python backend/scripts/seed_demo.py --population 4000

ingest:
	uv run python -m app.rag.ingest

# Borrower web app (React, apps/borrower) served by the API at /app, same origin
web:
	cd apps/borrower && npm ci && npm run build

web-serve: web
	@echo "Borrower web app: http://localhost:8000/app/  (dashboard: http://localhost:8000/)"
	uv run uvicorn app.main:app --port 8000

web-test:
	node apps/borrower/tests/e2e.mjs

# Regenerate design tokens for Flutter and the dashboard from apps/design_tokens.json
tokens:
	cd apps/mobile && dart run tool/gen_tokens.dart
	cd apps/dashboard && node scripts/gen-tokens.mjs

compose-up:
	docker compose -f infra/docker-compose.yml up -d

compose-down:
	docker compose -f infra/docker-compose.yml down

docker-build:
	docker compose build

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

docker-clean:
	docker compose down -v --remove-orphans

docker-smoke:
	bash infra/docker-smoke.sh
