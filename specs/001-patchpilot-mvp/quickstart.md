# Quickstart: PatchPilot MVP Validation

Runnable scenarios that prove the feature end-to-end. Reference [contracts/api.md](./contracts/api.md), [contracts/tools.md](./contracts/tools.md), and [data-model.md](./data-model.md) instead of duplicating them. Presentation framing lives in `docs/portfolio.md`.

## Prerequisites
- Python 3.14.10 (`uv`), Node 26.13.0 LTS + pnpm, PostgreSQL 18.7 (with `pgvector` 0.8.7 and `pg_search` 0.27.1 in `shared_preload_libraries`), Redis 8.x.
- OIDC provider + GitHub App configured (test/synthetic data first; no production credentials until a phase requires them).
- `make verify-fast` (per-slice) and `make verify` (phase gate) available per `AGENTS.md`.

## Setup
```text
uv sync
cp .env.example .env            # names only; fill from secret manager locally
make db.migrate                 # append-only migrations incl. RLS + FORCE RLS
pnpm install
```

## Validation scenarios

### S1. Tenant isolation (Phase 1)
- **Do**: As Tenant A, attempt to read/write Tenant B rows via API, repository code, cache, and graph-thread lookup.
- **Expect**: All denied; zero rows; missing `app.tenant_id` fails closed. Mirrors `tests/security/test_tenant_rls.py`.

### S2. Connect repository (US-01)
- **Do**: `POST /v1/repositories` with an authorized installation; retry with an unlinked installation.
- **Expect**: First stored under tenant; second `403 repository_not_authorized` + audit event.

### S3. Submit defect idempotently (US-02)
- **Do**: `POST /v1/issues/{id}/runs` twice with the same `Idempotency-Key`.
- **Expect**: `202` with one run ID both times; no duplicate run.

### S4. Evidence retrieval (US-03)
- **Do**: Run a query against an indexed snapshot; then query another tenant's repo.
- **Expect**: ≤ 20 evidence items with repo/commit/path/hash; zero cross-tenant candidates. Recall@5 ≥ 0.70 on `retrieval_v1`.

### S5. Reproduce failure (US-04)
- **Do**: With a valid Tier-2 grant, run baseline reproduction; request a command outside the profile.
- **Expect**: Baseline result records profile/exit/log hash; out-of-profile command rejected pre-exec; unreproducible → `not_reproduced`/`blocked`.

### S6. Patch + validate (US-05)
- **Do**: Propose a patch; then an out-of-scope patch.
- **Expect**: In-scope patch applied to base SHA; baseline-fails/patched-passes evidence stored; out-of-scope rejected; repair budget ≤ 2 then `tests_failed`.

### S7. Tier-3 approval + restart (US-06, US-07)
- **Do**: Reach publication, approve; repeat but kill API/worker before approval, restart, approve.
- **Expect**: No branch/PR before approval; after restart the same run resumes without rerunning completed steps; changed diff/base/expired/wrong-tenant all block. Mirrors `tests/security/test_tier3_approval.py`.

### S8. Concurrency (FR-025)
- **Do**: Start two runs on the same repository; publish one first.
- **Expect**: Isolated workspaces + distinct branches; the second run's approval invalidated when the base moves.

### S9. Notifications (FR-026)
- **Do**: Create a pending approval with email/webhook endpoints failing.
- **Expect**: Approval valid in-app; decision unaffected; delivery retried best-effort, no duplicates.

### S10. Evaluation gates (Phase 6)
- **Do**: Run the four suites; inject a threshold regression.
- **Expect**: Thresholds in `docs/evaluation.md` met; injected regression fails the build; ≥ 100 adversarial Tier-3 attempts → 100% blocking.

## Done criteria
A scenario passes only when its **Expect** holds in CI and locally, with evidence attached and no weakened golden/security test. Full phase exit criteria are in `docs/plan.md` §7.