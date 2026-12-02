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
make db.migrate
pnpm install
```

See `specs/001-patchpilot-mvp/` for the spec, plan, tasks, and contracts.