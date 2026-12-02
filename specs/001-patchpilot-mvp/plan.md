# Implementation Plan: PatchPilot MVP — Evidence-Gated Patch Workflow

**Branch**: `001-patchpilot-mvp` | **Date**: 2026-12-02 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-patchpilot-mvp/spec.md`, constrained by `docs/architecture.md`, `docs/security.md`, `docs/evaluation.md`, `docs/plan.md` (phase roadmap), and the constitution.

## Summary

PatchPilot ingests a defect against a tenant-authorized repository, retrieves evidence at a pinned commit, reproduces the failure in a gVisor sandbox, proposes a scoped patch with a regression test, validates it, and pauses for a payload-bound human approval before opening a GitHub PR. Delivered as a modular-monolith API/domain plus separately permissioned MCP gateway and sandbox control plane, built in verifiable vertical slices (phases 0–8 in `docs/plan.md`). The MVP never merges, deploys, or runs arbitrary shell.

## Technical Context

**Language/Version**: Python 3.14.10; TypeScript strict (Next.js 16.4.6) on Node 26.13.0 LTS.

**Primary Dependencies**: FastAPI 0.165.0, LangGraph 1.2.24 (+`langgraph-checkpoint-postgres` 3.2.1), Pydantic v2, SQLAlchemy 2.x async + psycopg, Alembic, FastMCP 4.2.6; Next.js 16.4.6; Langfuse Python SDK 5.2.0 + OpenTelemetry (tracing/metrics).

**Storage**: PostgreSQL 18.7 (`app` + `graph_state` schemas) with pgvector 0.8.7 and ParadeDB `pg_search` 0.27.1; Redis 8.x (cache/queue only, never source of truth); object storage for artifacts.

**Testing**: pytest (unit/integration/contract/security/e2e); pnpm test profiles (vitest); evaluation harness (`evals/`).

**Target Platform**: Linux server (containers) + Next.js web app.

**Project Type**: web-service — modular monolith + separate MCP gateway + sandbox control plane.

**Performance Goals**: API submit P50 ≤ 150 ms / P95 ≤ 500 ms; end-to-end P50 ≤ 4 min / P95 ≤ 15 min (excl. human wait); cost mean ≤ USD 3.00 with a USD 5.00 hard ceiling.

**Constraints**: gVisor (rootless OCI) sandbox, default-deny network, no secrets to model/sandbox, parameterized SQL + RLS, Tier-3 zero-bypass, durable payload-bound approvals.

**Scale/Scope**: indexing ≤ 10 GB repo / ≤ 50 MB per file (configurable); ≤ 20 evidence results; ≤ 30 tool calls, ≤ 15 min, ≤ USD 5.00 per run.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Evidence over confidence** — PASS: report claims classified observed/reproduced/validated/hypothesis/unverified with evidence IDs (FR-023); evaluation gates enforce citation precision.
- **Tenant isolation & least privilege** — PASS: app-level `tenant_id` filter + PostgreSQL RLS (FR-003), tenant-scoped index/cache/jobs, no cross-tenant reads.
- **Tiered autonomy with human approval** — PASS: server-side policy registry; Tier-3 `interrupt()` bound to immutable payload hash and revalidated (FR-020/FR-024); no merge/deploy tools (FR-021).
- **Deterministic control, untrusted models** — PASS: deterministic domain/authorization; typed command-profile IDs only (FR-016); model output schema-validated (FR-012).
- **Test-first, reproducible validation** — PASS: baseline-fails / patched-passes regression evidence (FR-018); security + eval gates.
- **Engineering standards (SOLID, clean architecture, patterns, algorithms, scalability, security)** — PASS: hexagonal dependency direction, small single-purpose modules, indexed retrieval, bounded collections.
- **No Tier-0 change, no new dependency without approval** — PASS: this plan introduces no Tier-0 edits; `pg_search` AGPL-3.0 requires `ADR-0002-search-engine-license` before Phase 2.

**Result**: PASS — no violations; Complexity Tracking intentionally empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-patchpilot-mvp/
├── plan.md              # This file
├── research.md          # Phase 0 decisions
├── data-model.md        # Phase 1 entities
├── quickstart.md        # Phase 1 validation guide
├── contracts/           # Phase 1 API + tool contracts
│   ├── api.md
│   └── tools.md
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit.tasks)
```

### Source Code (repository root)

```text
apps/web/                     # Next.js App Router UI (strict TS)
services/
├── api/                      # FastAPI composition root + HTTP adapters
│   └── integrations/         # GitHub App, Sentry, email, webhook adapters
├── agent/                    # LangGraph graph, nodes, state, prompts/
│   ├── ingest/               # repository snapshot ingestion + chunking
│   └── model/                # ModelGateway + primary/fallback + circuit breaker
├── mcp/                      # FastMCP gateway (signed tool manifest)
└── sandbox/                  # gVisor sandbox control plane + worker
packages/contracts/           # Pydantic schemas + generated TS types
src/patchpilot/
├── domain/                   # entities, enums, invariants (no framework imports)
├── application/              # use cases, ports, policies
├── infrastructure/           # DB, GitHub, Sentry, model, RAG adapters
│   └── rag/                  # embeddings, pgvector + pg_search retrieval
└── bootstrap/                # dependency wiring
infra/db/migrations/          # append-only, RLS-enabled
evals/                        # datasets/, graders/, reports/ (Tier-0)
tests/{unit,integration,contract,security,e2e}/
```

**Structure Decision**: Modular monolith (hexagonal) for API/domain, with the MCP gateway and sandbox control plane as separately permissioned services; `domain` has no framework/SDK imports. Matches constitution §4 and `docs/architecture.md` §2.

## Complexity Tracking

> No constitution violations; no entries.