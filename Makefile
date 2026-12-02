# PatchPilot developer tasks. See AGENTS.md §4.
.PHONY: verify verify-fast lint typecheck test db.up db.stop db.clear db.migrate eval

COMPOSE := docker compose --env-file .env -f infra/docker-compose.yml

verify: lint typecheck test
	@echo "verify complete"

verify-fast: lint
	@echo "verify-fast complete"

lint:
	uv run ruff check .
	uv run --no-project pnpm -r lint || true

typecheck:
	uv run mypy src
	uv run --no-project pnpm -r typecheck || true

test:
	uv run pytest -q

# On-demand local DB (ParadeDB + Redis). Data persists in the pgdata volume.
db.up:
	$(COMPOSE) up -d
	@echo "db up (localhost:$${POSTGRES_PORT:-5432})"

db.stop:
	$(COMPOSE) stop
	@echo "db stopped (data kept)"

db.clear:
	$(COMPOSE) down -v
	@echo "db cleared (containers + data removed)"

db.migrate:
	uv run alembic upgrade head

eval:
	uv run python -m evals.run_eval smoke