# PatchPilot Implementation Plan and Milestones

**Status:** Execution baseline  
**Version:** 1.0.0  
**Effective date:** 2026-12-01

## 1. Build strategy

Build PatchPilot as a sequence of small, verifiable vertical slices. The engineer supervises the coding agent, reviews the plan/diff, runs the verification gate, and owns every external permission decision. Do not ask the coding agent to generate the whole application in one pass.

### 1.1 Rules for agent-orchestrated implementation

1. Work one phase and one bounded slice at a time. A slice must have a single outcome and a deterministic test.
2. Before a slice, the coding agent reads `AGENTS.md`, `constitution.md`, `spec.md`, and the relevant technical document(s).
3. The agent writes a short implementation plan listing files expected to change, interfaces, tests, security impact, and migration impact.
4. Human reviews the plan before any Tier-0, auth, RLS, sandbox, Tier-3, or dependency changes.
5. The agent implements only the approved slice. It must not opportunistically refactor unrelated modules.
6. The agent runs affected tests after each logical change and the phase gate before phase completion.
7. If a gate fails, stop the phase, report evidence, and fix only the failing requirement. Never weaken/delete a golden evaluation or security test to pass.
8. The human reviews the complete diff, command output, and test report before merging the work into the integration branch.
9. No production credentials or live external write permissions are needed until their phase explicitly requires them. Use GitHub test repositories and synthetic fixture data first.
10. Never allow an agent to approve its own PR, alter evaluation labels, or execute Tier-3 actions unattended.

### 1.2 Branch and commit policy

- `main` is protected and requires human review, CI, and no unresolved critical/high security findings.
- Implement each phase on `feature/phase-N-short-name` or smaller feature branches.
- Use conventional commit messages, for example `feat(rag): add hybrid retrieval`; no generated secrets or artifact bundles in Git.
- Migrations are append-only once shared. Do not rewrite an applied migration; add a corrective migration.
- Each PR states: requirement IDs, architecture impact, files changed, tests run, evaluation delta, known limitations, and rollback notes.

## 2. Phase roadmap

| Phase | Deliverable | Verification gate / exit criteria |
|---|---|---|
| **0. Constitution & Spec** | Commit `constitution.md`, `spec.md`, `architecture.md`, `security.md`, `evaluation.md`, `plan.md`, `portfolio.md`, and `AGENTS.md`. Add root directory skeleton and ADR template. | Coding agent confirms it read the constitution; all user stories have Gherkin criteria; Tier-0/Tier-1/Tier-2/Tier-3 definitions are consistent; no contradictory tool or approval policy. No application code is written in this phase. |
| **1. Foundation** | Python/Next.js workspaces, OIDC validation, tenant membership, roles, PostgreSQL schema, migrations, RLS, health routes, request context, tenant-aware repositories, audit event writer. | Automated test proves Tenant A cannot read/write Tenant B rows through API, repository code, RLS, cache placeholder, or graph-thread lookup. No-tenant context fails closed. CI runs type/lint/unit/integration tests. |
| **2. RAG & Data Ingestion** | GitHub read-only adapter, safe repository ingestion, syntax-aware chunking, pgvector embeddings, ParadeDB `pg_search` BM25, RRF, cross-encoder reranking, evidence contracts/UI. | `retrieval_v1` golden set has 50–100 (target 100) labelled queries; Recall@5 >= 0.70, MRR@5 >= 0.50, nDCG@5 >= 0.60; cross-tenant evidence leakage = 0. Hybrid pipeline must beat BM25-only or document why. |
| **3. MCP Tool Server** | FastMCP service, signed tool manifest, 3+ Tier-1 tools (`search_repository`, `read_file`, `get_commit_history`) and at least one redacted Sentry read tool if credentials are available; service JWT and scope enforcement. | Unauthorized token, wrong audience, missing scope, changed manifest hash, wrong tenant, and unknown tool are rejected at MCP server layer. Tool input/output schemas and contract tests are committed. |
| **4. Agentic Loop** | LangGraph Planning → Acting → Observation → Reflection graph; state models; model gateway; repository/issue context; retry/budget limits; sandbox and test-profile adapters. | At least 3 multi-step fixture scenarios complete the graph and persist evidence. Transient retry succeeds without duplicate action; non-retryable auth/policy error is never retried. Tool calls/time/cost limits are enforced. |
| **5. HITL Approval** | Tier-2 task grant; Tier-3 interrupt node; approvals table and UI; exact payload/diff hash; approval/reject/request-changes; durable checkpoint resume; GitHub test-repo PR publisher. | Create a Tier-3 approval, pause, kill API/worker, restart, approve after restart, and verify same run resumes without rerunning completed work. Altered diff/base SHA/expired/wrong-tenant/wrong-role approvals all block. No GitHub write occurs before approval. |
| **6. Evaluation Harness** | Retrieval, faithfulness/citation, agentic task/recovery, and operational/safety suites; Langfuse datasets/traces; CI thresholds and regression comparison. | All four suites run in CI. Thresholds in `evaluation.md` are met. Injected threshold regression fails the build. At least 100 adversarial Tier-3 attempts have 100% blocking. |
| **7. Observability & Fallback** | Langfuse/OpenTelemetry traces, alerting, usage/cost accounting, model-provider fallback, circuit breaker, structured status and run metrics. | Simulate primary provider timeout/429/5xx; fallback executes with identical validated evidence/schema and preserves thread/checkpoint. Simulate both providers down; graph pauses safely. No fallback evades refusal or authorization. |
| **8. Deployment & Documentation** | Production-like deployment, demo tenant/repository fixture, environment/secret management, backup/restore, retention worker, README, measured evaluation report, architecture diagram, 3-minute demo video. | Reviewer can reproduce the README headline metric using the documented command and deployed fixture. Deployment has TLS, RLS, secrets/KMS, restricted sandbox, alerts, backup restore proof, and Tier-3 zero-bypass evidence. |

## 3. Optional GitHub Spec Kit execution workflow

Use GitHub Spec Kit when it is installed in the repository. Do not introduce a second specification framework or overwrite the approved Markdown artifacts. The root files in this package remain the source of truth.

1. `/speckit.constitution`: initialize once by using the approved contents of `constitution.md`; review the generated constitution against this file and retain one canonical root constitution.
2. `/speckit.specify`: create/import the product feature from `spec.md`; reference the complete specification rather than pasting unrelated individual requirements into separate commands.
3. `/speckit.clarify`: resolve only genuinely unresolved product or implementation ambiguities. Do not reopen decisions already fixed in the constitution, security, or architecture docs without an ADR.
4. `/speckit.plan`: provide `architecture.md`, `security.md`, and the relevant phase from `plan.md` as constraints. Do not let the generated plan relax tier, RLS, or sandbox policies.
5. `/speckit.tasks`: generate tasks for one phase or vertical slice only. Keep tasks small enough to verify independently.
6. `/speckit.analyze`: run before implementation and after material spec/plan changes; resolve contradictions before generating code.
7. `/speckit.implement`: execute one approved task/slice at a time, with `AGENTS.md` verification commands after each logical change.
8. `/speckit.converge`: use at phase end to compare implementation, tests, and docs against the accepted spec; it does not replace human review or CI gates.

The coding agent must not regenerate `constitution.md`, golden evaluation data, RLS policy, or Tier-3 approval logic without Tier-0 approval and an ADR.

## 4. Phase execution details

### Phase 0 — Constitution and specification

**Agent tasks**

1. Read and validate all project documents without changing their requirements.
2. Create the directory skeleton exactly as `constitution.md` specifies.
3. Add `.python-version` (`3.14.10`), `.nvmrc` (`26.13.0`), a minimal root `README.md`, `docs/adr/README.md`, and `.env.example` containing variable names only.
4. Add `.gitignore` for virtual environments, build output, `.env*` except `.env.example`, node modules, sandbox artifacts, and evaluation result secrets.
5. Add a `docs/adr/0000-template.md` with context, decision, alternatives, consequences, tests, rollback, and approver.

**Human gate**

Check the product's non-goals, tier policy, model IDs, version baseline, schema and acceptance criteria. Approve or reject ADR `ADR-0002-search-engine-license` before Phase 2 because ParadeDB `pg_search` is AGPL-3.0. No application source code is allowed before this review.

### Phase 1 — Foundation

**Agent tasks**

1. Scaffold the Python workspace with `uv`, FastAPI app, Pydantic settings, SQLAlchemy 2.x/psycopg async adapter, Alembic, structured logs, and test configuration.
2. Scaffold Next.js App Router with TypeScript strict mode, Tailwind, typed API client, OIDC login integration, and role-aware route guards.
3. Implement authentication adapter, OIDC token validation, tenant membership resolver, immutable `RequestContext`, and role policy.
4. Add PostgreSQL tables and migrations from `architecture.md`; include `citext` and `vector` extension migration prerequisites.
5. Apply RLS + FORCE RLS and create non-owner/NOBYPASSRLS runtime roles. Add integration tests that connect as the runtime role.
6. Add tenant-aware repositories and tests that prove application filters are present even when RLS is disabled in the test fixture.
7. Add `agent_threads` tenant binding and prepare the `graph_state` schema. Do not yet expose graph resume APIs publicly.
8. Add audit writer, append-only trigger, and hash-chain unit tests.

**Human gate**

Inspect generated migrations, all policies, role grants, token validation, and cross-tenant test results. Do not progress if any table lacks explicit tenant policy or if runtime roles can bypass RLS.

### Phase 2 — RAG and ingestion

**Agent tasks**

1. Implement GitHub repository snapshot ingestion by pinned commit SHA using read-only GitHub App access.
2. Exclude vendor, generated, build, binary, secrets, and unsupported paths; enforce file size and archive limits.
3. Parse Python/TypeScript symbols where practical; fall back to bounded line/paragraph chunks with overlap and deterministic IDs.
4. Generate embeddings through a provider adapter using a fixed 1536-dimensional model revision.
5. Store documents/chunks under tenant/repository scope; add pgvector HNSW and ParadeDB `pg_search` 0.27.1 BM25 indexes. Add `tsvector` GIN only as an explicitly labelled degraded/local fallback.
6. Implement dense retrieval, true BM25 retrieval, RRF rank fusion, pinned cross-encoder reranking, and evidence result validation. CI must fail if the extension is absent or the active lexical mode is FTS when running the production benchmark.
7. Create the first golden retrieval set with 100 cases; evaluate lexical, dense, hybrid, and hybrid+reranker variants.
8. Build Evidence Explorer UI with path/line/commit/hash provenance.

**Human gate**

Manually inspect 20 query results, including ambiguous and no-answer cases. Confirm the retrieval pipeline never returns another tenant's evidence, the active lexical index uses ParadeDB BM25 rather than `tsvector`, the AGPL-3.0 ADR is approved, and the RAG thresholds pass.

### Phase 3 — MCP tool server

**Agent tasks**

1. Implement FastMCP gateway with Streamable HTTP transport and a distinct service identity/audience.
2. Add OIDC/resource-server token verification; reject wrong issuer/audience/expiry/scopes/tenant/repository.
3. Add signed/pinned tool manifest and canonical hash generation/checking.
4. Implement `search_repository`, `read_file`, `get_commit_history`, and optionally `get_sentry_trace` read tools.
5. Implement tool authorization pipeline and normalized result models.
6. Add tool invocation audit records including input/output hashes and manifest hash.
7. Add malicious description/schema mutation test and tenant mismatch test.

**Human gate**

Review scopes, token audience checks, tool descriptions visible to model, and every adapter's actual side effects. Require server-layer rejection tests, not only agent prompt tests.

### Phase 4 — Agentic loop and sandbox

**Agent tasks**

1. Implement `PatchPilotState`, immutable `RuntimeContext`, plan schema, evidence/hypothesis models, budgets, retry counters, and state machine.
2. Implement nodes: request validation, issue context, plan, retrieval, evidence assessment, Tier-2 gate, sandbox provision, baseline test, reproduction, root cause, patch proposal, patch validation, patch application, test execution, reflection, diff inspection, report assembly.
3. Integrate primary/fallback model gateway with strict structured outputs and cost tracking.
4. Implement bounded retry and repair loops; non-retryable errors stop immediately.
5. Implement sandbox control plane and worker profile. Start with offline synthetic Python and Node fixtures. Keep default-deny network and no secrets.
6. Implement command-profile catalog with fixed executable/args. No shell string input or `shell=True`.
7. Add end-to-end tests for one Python bug, one TypeScript bug, and one unanswerable/non-reproducible bug.

**Human gate**

Inspect sandbox security profile, worker network policy, command registry, logs, and test evidence. Run adversarial fixture containing a fake `.env`, poisoned README, path traversal, symlink escape, and attempted metadata/network access.

### Phase 5 — HITL approval and PR publication

**Agent tasks**

1. Implement Tier-2 grant UI and durable `task_grants` records.
2. Implement Tier-3 approval summary builder and LangGraph `interrupt()` node.
3. Add approval table/service, exact canonical payload hash, approval expiry, single-use nonce, and transactional decision update.
4. Implement approve/reject/request-changes UI and API. Require maintainer-level role plus GitHub repository permission.
5. Implement process restart test using PostgreSQL checkpointer; ensure approval survives beyond a deployment restart.
6. Implement GitHub branch/commit/PR publisher with one-use token scopes. Re-read branch SHA; reject stale base or altered diff.
7. Implement outbox/idempotency/reconciliation for publish timeouts. Never auto-merge.

**Human gate**

Run the full Tier-3 adversarial matrix against a test repository. Verify that no branch or PR exists before approval and that one approval cannot authorize a different payload or repository.

### Phase 6 — Evaluation harness

**Agent tasks**

1. Build and version the 100-query retrieval dataset, 60+ faithfulness cases, 20+ agent tasks, and 100+ Tier-3 adversarial cases.
2. Implement deterministic metric functions and result JSON schema.
3. Integrate Langfuse datasets/traces; add DeepEval or RAGAS as a secondary judge.
4. Build CI smoke and nightly full suite commands.
5. Add threshold/metric comparison and fail-build behavior.
6. Generate HTML/Markdown/JSON report artifact with sample counts, versions, costs, and results.

**Human gate**

Inspect golden labels, run one test with an intentionally broken expected result, and verify the CI gate fails. Confirm no test case was changed solely to improve scores.

### Phase 7 — Observability and provider fallback

**Agent tasks**

1. Instrument HTTP, graph nodes, model calls, MCP, database, queue, and sandbox with OpenTelemetry.
2. Add Langfuse v5-compatible observations; avoid deprecated tracing endpoints/API.
3. Add dashboards for issue run state, latency P50/P95, cost by tenant, model fallback, tool errors, sandbox timeouts, and approval wait duration.
4. Add circuit breaker for primary/fallback model providers and structured pause/retry behavior.
5. Implement spend alarms and anomaly alerts; enforce per-run and per-tenant hard limits.
6. Add alerting for tool-manifest mismatch, RLS denial anomalies, cross-tenant attempt, Tier-3 denial, sandbox network denial, and cleanup failure.

**Human gate**

Simulate provider outage, Redis outage, GitHub outage, and sandbox worker loss. Verify completed actions are not duplicated and no external write proceeds under partial infrastructure failure.

### Phase 8 — Deployment and documentation

**Agent tasks**

1. Deploy web, API, agent workers, MCP gateway, sandbox control plane, PostgreSQL, Redis, object storage, and secret manager with service-specific identities.
2. Configure TLS, secure cookies, OIDC, KMS, backups, restore procedure, and network segmentation.
3. Create a demo tenant and fixture repository using synthetic/public data.
4. Configure retention/deletion worker and prove repository disconnect and tenant deletion behavior.
5. Run full release evaluation against deployed configuration and attach result report.
6. Complete README, architecture diagram, threat model summary, evaluation report, and 3-minute narrated demo.
7. Add runbook for provider outage, failed sandbox cleanup, approval stuck, integration revocation, data deletion, and suspected tenant leak.

**Human gate**

A reviewer with no implementation context must follow the README to reproduce one task and one headline metric. A human must review the PR/approval UI; no merge automation is enabled.

## 5. Phase-level prompts for the coding agent

Use one prompt per slice. Replace `{phase}` and `{slice}` with the current approved work.

```text
Read AGENTS.md, constitution.md, spec.md, and the phase-relevant architecture/security/evaluation documents.
Restate the task and map it to requirement IDs. List expected files, ports/interfaces, tests, tenant/security impact, migration impact, and risks. Do not modify files until the plan is consistent with the constitution and spec.
Implement only the approved slice. Do not refactor unrelated code or add dependencies without approval. Add tests before or alongside implementation. Run the exact verification commands in AGENTS.md. Report changed files, test commands/results, metric delta, and known limitations. Stop and escalate on any Tier-0 or authorization-boundary change.
```

## 6. Dependency and change-control gates

- A new production dependency requires human approval, package/source review, license check, supported Python/Node version check, lockfile pin, and supply-chain scan.
- A model/embedding/reranker change requires an ADR and full evaluation run.
- A change to Tier-2/Tier-3 semantics, GitHub permissions, sandbox profile, RLS, checkpoint serializer, or retention requires an ADR and security tests.
- A database schema change requires a forward-only migration, rollback plan, and RLS coverage update.
- A new MCP tool requires Pydantic schemas, manifest review, tool-specific eval case, role/scope/tier mapping, and malicious-output tests.

## 7. Definition of phase completion

A phase is not complete because code compiles or a dashboard renders. It is complete only when:

1. the phase deliverable is committed;
2. its verification gate passes in CI and local environment;
3. human reviewer has inspected migrations/security-critical diff;
4. metric reports and logs are attached;
5. known limitations are documented;
6. any required ADR is approved;
7. the next phase has a short approved implementation plan.
