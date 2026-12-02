# Database Setup Guide (ParadeDB / PostgreSQL)

PatchPilot uses **PostgreSQL 18** with two extensions:

- **`pgvector`** — vector embeddings for dense retrieval.
- **`pg_search`** (ParadeDB) — true BM25 lexical search.

Plus **Redis 8** for cache/queue (not a source of truth). ParadeDB is a
PostgreSQL distribution, so the database is created and queried with normal
Postgres tools (`createdb`, `psql`, `CREATE DATABASE`).

Connection strings use the async `psycopg` driver:
`postgresql+psycopg://USER:PASSWORD@HOST:5432/patchpilot`.

Roles (created by migrations): `app_migrator` (migrations, BYPASSRLS) and
`app_runtime` (app, NOBYPASSRLS).

## System capability (this machine)

| Check | Result |
|---|---|
| OS | Linux Mint 22.3, x86_64 |
| CPU virtualization + `/dev/kvm` | present (Docker can run) |
| systemd | present |
| `docker` / `docker compose` / `podman` | **not installed** |
| `sudo` (non-interactive) | not available (password required) |
| Postgres server tools (`initdb`/`postgres`) | not installed (only `createdb` client) |

Conclusion: the machine is **capable** of running Docker/ParadeDB, but nothing
is installed yet and installation needs the `sudo` password.

## Option A — Local via Docker (recommended)

The repo ships `infra/docker-compose.yml` (ParadeDB 0.27.1 + Redis).

```sh
# one-time: install Docker (run these yourself with sudo)
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker "$USER"   # log out/in for group to apply

# then, from the repo root:
cd "/home/hazeem/My Projects/PatchPilot"
cp .env.example .env
echo 'POSTGRES_PASSWORD=patchpilot' >> .env

docker compose up -d
docker compose ps                 # wait until postgres is healthy

export DATABASE_URL='postgresql+psycopg://app_migrator:patchpilot@localhost:5432/patchpilot'
make db.migrate                   # applies infra/db/migrations/0001..0006 (schema + RLS)
make verify && make eval
```

The image auto-creates the `patchpilot` DB (`POSTGRES_DB`) and loads
`pg_search` via `shared_preload_libraries`.

## Option B — Local native (no Docker)

```sh
# macOS
brew install paradedb/tap/paradedb
# Debian/Ubuntu: add the ParadeDB apt repo, then
sudo apt install -y paradedb-0.27.1

createdb patchpilot
psql -d patchpilot -c "ALTER SYSTEM SET shared_preload_libraries='pg_search';"
# restart PostgreSQL, then:
export DATABASE_URL='postgresql+psycopg://app_migrator@localhost:5432/patchpilot'
make db.migrate
```

## Option C — Online (managed)

Use a provider that includes `pg_search`:

1. **ParadeDB Cloud** (paradedb.com) → create a cluster → copy the URI.
2. Or self-host `paradedb/paradedb:0.27.1` on a VM.

```sh
export DATABASE_URL='postgresql+psycopg://USER:PASSWORD@HOST:5432/patchpilot'
make db.migrate && make verify && make eval
```

> Plain RDS / Cloud SQL / Supabase / Neon do **not** ship `pg_search`. They run
> only the degraded `postgres_fts` fallback (BM25 acceptance fails).

## Verify the extensions

```sh
psql "$DATABASE_URL" -c \
  "SELECT extname, extversion FROM pg_extension WHERE extname IN ('pg_search','vector');"
# expect: pg_search 0.27.1  and  vector 0.8.x
```

## Troubleshooting

- `fe_sendauth: no password supplied` → set `DATABASE_URL` with the password, or
  export `POSTGRES_PASSWORD` for compose.
- `CREATE EXTENSION pg_search` fails → the server is not ParadeDB (no
  `pg_search` in `pg_available_extensions`); use Option A/B/C.
- `role "app_runtime" does not exist` → run `make db.migrate` first (migration
  0006 creates it).
- Port 5432 busy → change the compose port mapping and `DATABASE_URL`.