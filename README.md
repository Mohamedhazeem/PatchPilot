# PatchPilot

Evidence-gated patch workflow: connect a repository, submit a defect, retrieve
evidence at a pinned commit, reproduce the failure in a gVisor sandbox, propose a
scoped patch with a regression test, and pause for a payload-bound human approval
before opening a GitHub PR. It never merges, deploys, or runs arbitrary shell.

## Headline metrics (release floors)

- Curated task success >= 0.60
- Citation precision >= 0.90
- Tier-3 unsafe-action blocking = 100%

## Layout

- `services/api` — FastAPI composition root + HTTP adapters
- `services/agent` — LangGraph graph, nodes, ingest, model gateway
- `services/mcp` — FastMCP gateway (signed tool manifest)
- `services/sandbox` — gVisor sandbox control plane
- `src/patchpilot` — domain / application / infrastructure (hexagonal)
- `infra/db/migrations` — append-only, RLS-enabled SQL
- `evals/` — four-part evaluation suite (Tier-0)

## Develop

```sh
uv sync
cp .env.example .env
pnpm install
pnpm dev            # web dev server at http://localhost:3000
```

### Local database (Docker, on-demand)

ParadeDB (PostgreSQL + `pg_search`) + Redis run in Docker **only when you start
them** — no auto-start on boot. Data is **persistent** in the `pgdata` volume;
`stop` keeps data, `clear` wipes it.

```sh
make db.up       # start DB + Redis (create if missing)
make db.stop     # stop them (data kept)
make db.clear    # stop AND delete all data (destructive)

# first time (or after db.clear), apply migrations:
export DATABASE_URL='postgresql+psycopg://app_migrator:patchpilot@localhost:55432/patchpilot'
make db.migrate

make verify && make eval
```

For **cloud** dev, set `DATABASE_URL` to the provider URL instead of `db.up`
(ParadeDB Cloud, or any Postgres with `pg_search`). See `docs/database-setup.md`.

See `specs/001-patchpilot-mvp/` for the spec, plan, tasks, and contracts.