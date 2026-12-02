---
description: "Task list for PatchPilot MVP"
---

# Tasks: PatchPilot MVP — Evidence-Gated Patch Workflow

**Input**: Design documents from `/specs/001-patchpilot-mvp/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/
**Tests**: Included where the constitution mandates them (security, RLS, Tier-3, e2e).
**Organization**: Grouped by user story for independent implementation/testing.

## Format: `[ID] [P?] [Story] Description`
- **[P]**: parallelizable (different files, no incomplete deps)
- **[Story]**: US1–US8 (setup/foundational/polish have no story label)

## Phase 1: Setup (Shared Infrastructure)
- [X] T001 Create repo skeleton per plan.md (apps/web, services/*, packages/contracts, src/patchpilot/*, infra/db/migrations, evals, tests)
- [X] T002 [P] Init Python workspace (uv, pyproject.toml) with FastAPI 0.165.0, LangGraph 1.2.24, Pydantic v2, SQLAlchemy async, Alembic
- [X] T003 [P] Init Next.js 16.4.6 app in apps/web (strict TS, Tailwind, typed API client)
- [X] T004 [P] Configure Ruff, mypy, pytest, pnpm lint in pyproject.toml and .github/workflows/ci.yml
- [X] T005 [P] Add .python-version (3.14.10), .nvmrc (26.13.0), .env.example (names only)
- [X] T006 [P] Add docs/adr/0000-template.md and an APPROVED ADR-0002-search-engine-license (human approval recorded) before enabling pg_search

## Phase 2: Foundational (Blocking Prerequisites)
**⚠️ No user story work begins until this phase is complete.**
- [X] T007 Create `app` + `graph_state` schemas and pgcrypto/citext/vector/pg_search extension migration in infra/db/migrations (GATED on approved ADR-0002 from T006)
- [X] T008 Create tenants, app_users, tenant_memberships tables migration in infra/db/migrations (composite PKs, tenant_id)
- [X] T009 [P] Create external_connections, repositories, issues, agent_runs, agent_threads migration in infra/db/migrations
- [X] T010 [P] Create task_grants, approvals, outbox_events, artifacts migration in infra/db/migrations (payload_hash, expires_at>approved_at)
- [X] T011 [P] Create repository_documents, retrieval_chunks (vector(1536), tsvector, pg_search) + indexes migration in infra/db/migrations
- [X] T012 [P] Create tool_invocations, usage_events, audit_events (hash-chained) migration in infra/db/migrations
- [X] T013 Enable RLS + FORCE RLS + NOBYPASSRLS runtime roles on all tenant tables in infra/db/migrations
- [X] T014 Implement `app.current_tenant_id()` + `SET LOCAL` request context in src/patchpilot/infrastructure
- [X] T015 [P] Implement OIDC validation + membership resolver + immutable RequestContext in services/api
- [X] T016 [P] Implement role policy + tenant-aware repository base in src/patchpilot/application
- [X] T017 [P] Implement audit writer + hash-chain in src/patchpilot/infrastructure
- [X] T018 [P] Implement settings/config + ModelGateway skeleton in src/patchpilot/bootstrap
- [X] T019 Add error-envelope + structured-logging middleware in services/api

**Checkpoint**: Foundation ready — stories proceed in priority order.

## Phase 3: User Story 1 - Connect a repository (P1) 🎯 MVP
- [X] T020 [P] [US1] GitHub App connection adapter in services/api/integrations
- [X] T021 [US1] POST/GET /v1/repositories in services/api (maintainer/admin; 403 repository_not_authorized)
- [X] T022 [US1] Envelope-encrypt installation credentials + status transitions (revoked fails closed) in services/api/integrations
- [X] T023 [P] [US1] Security test: cross-tenant repo read denied in tests/security

## Phase 4: User Story 2 - Submit a defect (P1)
- [X] T024 [P] [US2] POST /v1/issues (github_issue|sentry_event|manual_report) in services/api
- [X] T025 [US2] POST /v1/issues/{id}/runs with Idempotency-Key + request_hash in services/api
- [X] T026 [P] [US2] Run state machine (15 states, legal transitions only) in src/patchpilot/domain
- [X] T027 [P] [US2] Integration test: idempotent run creation in tests/integration

## Phase 5: User Story 3 - Evidence-backed retrieval (P1)
- [X] T028 [P] [US3] GitHub snapshot ingestion by pinned commit in services/agent/ingest
- [X] T029 [US3] Syntax-aware chunking + 1536-dim embeddings (stored revision) in src/patchpilot/infrastructure/rag
- [X] T030 [US3] Hybrid retrieval: pgvector + pg_search BM25 + RRF(k=60) + cross-encoder rerank in services/agent
- [X] T031 [P] [US3] EvidenceRef validation + tenant/repo/commit scoping
- [X] T032 [P] [US3] E2E test: Recall@5 ≥ 0.70 + zero cross-tenant in tests/e2e

## Phase 6: User Story 4 - Reproduce the failure (P1)
- [X] T033 [P] [US4] gVisor sandbox control plane + worker in services/sandbox (rootless, default-deny)
- [X] T034 [US4] Command-profile allowlist + provision_sandbox/run_test_suite in services/sandbox
- [X] T035 [US4] Baseline reproduction + evidence (profile/exit/log hash) recording
- [X] T036 [P] [US4] Security test: out-of-profile rejected + network_denied in tests/security

## Phase 7: User Story 5 - Generate and validate a patch (P1)
- [X] T037 [P] [US5] Patch proposal + structured unified-diff parser in services/agent
- [X] T038 [US5] Scope/size/base-SHA validation + SHA-256 diff hash in services/agent
- [X] T039 [US5] Targeted+regression tests + reflection/repair (≤2) in services/agent
- [X] T040 [P] [US5] E2E test: out-of-scope rejected + baseline-fails/patched-passes in tests/e2e

## Phase 8: User Story 6 - Review and approve a PR (P2)
- [X] T041 [P] [US6] Tier-3 interrupt node + canonical PRActionPayload in services/agent
- [X] T042 [US6] Approvals decision API + role/scope/payload recheck in services/api
- [X] T043 [US6] GitHub publisher (branch/commit/PR, one-use scope, base-SHA recheck) in services/api/integrations
- [X] T044 [P] [US6] Security test: no PR before approval + altered diff/base blocks in tests/security

## Phase 9: User Story 7 - Resume after restart (P2)
- [X] T045 [P] [US7] AsyncPostgresSaver checkpoints + agent_threads binding in services/agent
- [X] T046 [US7] Durable approvals + resume endpoint (run ID only) in services/api
- [X] T047 [P] [US7] E2E test: restart resume without rerunning completed steps in tests/e2e

## Phase 10: User Story 8 - Operate safely across tenants (P2)
- [X] T048 [P] [US8] Tenant-scope cache/queue/artifacts + short-lived presigned URL binding
- [X] T049 [US8] RLS + application-filter denial coverage across surfaces in tests/security
- [X] T050 [P] [US8] Security test: full cross-tenant matrix (DB/API/cache/files/threads/jobs) in tests/security

## Phase 11: Polish & Cross-Cutting Concerns
- [X] T051 [P] Evaluation harness (4 suites) + CI thresholds + regression gate in evals/
- [X] T052 [P] Observability (Langfuse/OTel), cost accounting, and alerts in services/*/telemetry
- [X] T053 [P] Model fallback + circuit breaker (never on policy refusal) in services/agent/model
- [X] T054 [P] Deployment (compose/infra), TLS/KMS, backup/restore, retention worker in infra/
- [X] T055 [P] README + architecture diagram + seeded demo fixture (per docs/portfolio.md)
- [X] T056 Run quickstart.md S1–S10 validation and `make verify`

## Phase 12: Analyze Remediation (Cross-Cutting Gaps)
**Purpose**: Close coverage/consistency gaps found by `/speckit.analyze`.
- [X] T057 [P] [US3] Planner node + capability registry + unknown/unbounded-action rejection in services/agent (FR-011)
- [X] T058 [P] [US5] Investigation report builder + per-claim classification in services/agent (FR-023)
- [X] T059 [P] [US6] Notification dispatcher (in-app + email + signed webhook, idempotent, retry) in services/api/integrations (FR-026)
- [X] T060 [P] MCP signed tool manifest + allowlist + rejection of dangerous tools in services/mcp (FR-021)
- [X] T061 [P] Model-output schema + domain validation before effect in services/agent (FR-012)
- [X] T062 [P] Foundational RLS denial test in tests/security (Phase 2 evidence) (DoD)
- [X] T063 [P] [US4] Secret-non-exposure test (model/sandbox input) in tests/security (FR-015)
- [X] T064 [P] [US5] Concurrency integration test (isolated workspace, base-move invalidation) in tests/integration (FR-025)
- [X] T065 [P] [US3] Labelled `postgres_fts` fallback guard + test in tests/e2e (FR-009)
- [X] T066 [P] USD 5 hard-stop budget enforcement test in tests/security (FR-014, SC-008)
- [X] T067 [P] 100-adversarial Tier-3 volume test in tests/security (SC-006)
- [X] T068 [P] Regenerate OpenAPI + shared TS contracts and run prod build/typecheck in .github/workflows/ci.yml (DoD)
- [X] T069 [P] Transient tool-call recovery ≥ 0.70 eval metric in evals/ (SC-009)

## Dependencies & Execution Order
- **Setup (P1)**: none. **Foundational (P2)**: after Setup — BLOCKS all stories.
- **US1–US5 (P1)**: after Foundational; sequential priority (US1→US5) for a single MVP thread.
- **US6–US8 (P2)**: after Foundational; US6 depends on US5, US7 depends on US6, US8 continuous.
- **Polish (P11)**: after all target stories.

### Within a story
- Tests before/with implementation; models → services → endpoints → integration.
- Story complete and independently testable before the next priority.

### Parallel opportunities
- All [P] setup/foundational tasks run in parallel; models/tests within a story run in parallel.
- Separate worktrees per coder (Agent Manager) so parallel stories don't collide.

## Implementation Strategy
### MVP first (US1)
1. Phase 1 Setup → 2. Phase 2 Foundational → 3. Phase 3 US1 → **STOP & VALIDATE** (S1–S3).
### Incremental delivery
- Add US2→US5 (P1) one at a time, validating each; then US6→US8 (P2); then Polish.
- Each story adds value without breaking prior stories; commit per task/logical group.

## Notes
- [P] = different files, no incomplete deps; [Story] maps task → user story.
- Never weaken a golden or security test to pass; stop at any checkpoint to validate.
- 69 tasks total: Setup 6, Foundational 13, US1–US8 (4/4/5/4/4/4/3/3), Polish 6, Remediation 13.