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
```

### Local database (Docker)

ParadeDB (PostgreSQL + `pg_search`) + Redis run in Docker. The **data is
persistent** in the `pgdata` volume; containers are recreated from the image but
keep the data. With `restart: unless-stopped` they also auto-start when Docker
starts.

```sh
# start (creates containers if missing; keeps data)
export POSTGRES_PASSWORD=patchpilot POSTGRES_PORT=55432 REDIS_PORT=56379
docker compose --env-file .env -f infra/docker-compose.yml up -d

# status / logs
docker compose --env-file .env -f infra/docker-compose.yml ps
docker compose --env-file .env -f infra/docker-compose.yml logs -f postgres

# stop (keeps containers + data) / start again
docker compose --env-file .env -f infra/docker-compose.yml stop
docker compose --env-file .env -f infra/docker-compose.yml start

# close (removes containers + network, KEEPS the data volume)
docker compose --env-file .env -f infra/docker-compose.yml down

# close AND delete all data (destructive)
docker compose --env-file .env -f infra/docker-compose.yml down -v
```

Then:
```sh
export DATABASE_URL='postgresql+psycopg://app_migrator:patchpilot@localhost:55432/patchpilot'
make db.migrate      # first time only (or after down -v)
make verify && make eval
```

See `docs/database-setup.md` for native/online options and troubleshooting.

See `specs/001-patchpilot-mvp/` for the spec, plan, tasks, and contracts.