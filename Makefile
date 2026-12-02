# PatchPilot developer tasks. See AGENTS.md §4.
.PHONY: verify verify-fast lint typecheck test db.migrate eval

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

db.migrate:
	uv run alembic upgrade head

eval:
	uv run python -m evals.run_eval smoke