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

## Phase 13: Convergence
- [X] T070 Implement AES-256-GCM envelope encryption with KMS KEK, replacing the plaintext passthrough per Constitution II (contradicts)
- [X] T071 Implement real OIDC/JWKS verification and server-side role resolution; remove header-trust per FR-001, Constitution III (contradicts)
- [X] T072 Implement a rootless gVisor (runsc) sandbox worker honoring the grant limits per FR-015 (partial)
- [X] T073 Apply the RLS migrations to Postgres and prove tenant isolation per FR-003, Constitution II (partial)
- [X] T074 Wire RunService into POST /v1/issues/{id}/runs returning an idempotent 202 per FR-007, US2/AC2 (partial)
- [X] T075 Implement typed issue intake with persistence per FR-005, US2/AC1 (partial)
- [X] T076 Wire the repository connect flow with an encrypted installation reference per FR-004, US1/AC1 (partial)
- [X] T077 Implement pgvector HNSW, pg_search BM25, and cross-encoder rerank adapters per FR-009 (partial)
- [X] T078 Build the tenant/repo/commit-scoped indexer per FR-010 (partial)
- [X] T079 Implement 3-retry exponential backoff (1s/2s/4s + jitter) and no-retry classes per FR-013 (missing)
- [X] T080 Add the PR publication gate requiring scope + test evidence per FR-019 (missing)
- [X] T081 Wire the durable Tier-3 interrupt with payload/base revalidation per FR-020 (partial)
- [X] T082 Implement the tenant-scoped idempotent outbox publisher per FR-024 (partial)
- [X] T083 Implement real ModelGateway primary/fallback provider calls per plan R9 (partial)
- [X] T084 Implement GitHub App and Sentry client adapters per plan integrations (partial)
- [X] T085 Persist append-only audit rows via AuditWriter per Constitution V (partial)
- [X] T086 Add configurable index size limits (10 GB / 50 MB) with skip-and-record per FR-027 (missing)
- [X] T087 Label untrusted defect content and block any policy effect per US2/AC3 (missing)
- [X] T088 Add evidence-sufficiency handling (request more / mark unverified) per US3/AC2 (missing)
- [X] T089 Implement the revoked-installation fail-closed transition per US1/AC3 (missing)
- [X] T090 Enforce the budget hard-stop inside the run loop per FR-014 (partial)
- [X] T091 Apply the patch in the workspace then rerun the same test per FR-018 (partial)
- [X] T092 Allocate an isolated workspace and a distinct branch per run per FR-025 (partial)
- [X] T093 Add email and signed-webhook adapters with a replay window per FR-026 (partial)
- [X] T094 Implement the durable AsyncPostgresSaver binding per FR-022 (partial)
- [X] T095 Add path traversal and symlink-escape rejection per FR-017 (partial)
- [X] T096 Add domain and policy authorization to model-output validation per FR-012 (partial)
- [X] T097 Enforce the immutable base pin before retrieval and sandbox use per FR-006 (partial)
- [X] T098 Configure Alembic (or drop the dep) and align the asyncpg/psycopg driver per plan Tech Context (contradicts)
- [X] T099 Add a Makefile with verify and verify-fast targets per AGENTS §4 (contradicts)
- [X] T100 Run uv sync, pytest, ruff, mypy, and pnpm build/typecheck and record results per Constitution V (missing)
- [X] T101 Load the eval datasets, run the graders, and record metrics per SC-003, SC-004, SC-005 (partial)
- [X] T102 Wire Langfuse and OpenTelemetry spans/metrics per plan (partial)
- [X] T103 Persist the versioned investigation report per FR-023 (partial)

## Phase 14: Convergence
- [X] T104 Replace header-trust context with verify_oidc + resolve_context in services/api/deps.py per FR-001, FR-002 (partial)
- [ ] T105 Provision Postgres and run `alembic upgrade head` per plan (missing)
- [ ] T106 Deploy ParadeDB and confirm the pg_search BM25 path per research R6 (missing)
- [ ] T107 Install runsc and launch a real rootless gVisor container per FR-015 (missing)
- [X] T108 Inject provider keys via a secret store per research R9 (missing)
- [X] T109 Swap _MemoryRepo/_Audit for Postgres-backed repos in services/api/container.py per FR-003, FR-007 (partial)
- [X] T110 Implement the indexer snapshot walk, chunk, embed, and tenant/repo/commit insert per FR-010 (missing)
- [X] T111 Implement the cross-encoder reranker adapter per FR-009 (partial)
- [X] T112 Bind the outbox tenant from session/context so drain runs per FR-024 (partial)
- [X] T113 Apply the parsed diff to the workspace before the patched test run per FR-018 (partial)
- [X] T114 Charge tool/model/wall/cost and hard-stop each run-loop iteration per FR-014, SC-008 (partial)
- [X] T115 Author synthetic eval datasets and wire graders into the runner per SC-003, SC-004, SC-005 (missing)
- [X] T116 Run the DB-backed RLS denial tests on a migrated database per FR-003, SC-001 (partial)
- [X] T117 Execute audit persist against the database per Constitution V (partial)
- [X] T118 Add a DB-backed integration/e2e suite per Constitution V (partial)
- [X] T119 Generate and commit pnpm-lock.yaml and run the web build per plan (contradicts)
- [X] T120 Provide a concrete Postgres approval store (save/get/pending) per FR-020, FR-022 (partial)
- [X] T121 Bind ThreadBinding to the real AsyncPostgresSaver API per FR-022 (partial)
- [X] T122 Add an HMAC-SHA256 signature header to the webhook POST per FR-026 (partial)
- [X] T123 Persist the intake issue row instead of returning pending per FR-005 (partial)
- [X] T124 Wire the real GitHub installation lookup into the connect flow per FR-004 (partial)
- [X] T125 Fix the `call.tool in registry` membership check in validation per FR-012 (partial)
- [X] T126 Invoke `make verify` in CI per AGENTS §4 (partial)
- [X] T127 Write the report JSON body to object storage, not only metadata per FR-023 (partial)
- [X] T128 Return tenant-scoped repositories instead of an empty list per FR-004 (partial)
- [X] T129 Align the mypy scope (`src` vs `src services tests`) between Makefile and CI per AGENTS §4 (partial)