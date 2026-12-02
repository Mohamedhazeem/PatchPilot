# Contract: HTTP API (PatchPilot MVP)

From `docs/spec.md` §8. All `/v1` routes require OIDC; tenant/role/repository access is resolved server-side. Errors use the envelope `{ "error": { code, message, request_id, retryable } }` and never leak stack traces, SQL, secrets, hostnames, or cross-tenant existence.

| Method + route | Purpose | Authorization |
|---|---|---|
| `GET /health/live` | Process liveness | Public probe (no dependency detail) |
| `GET /health/ready` | DB/Redis/provider readiness | Internal probe |
| `GET /v1/me` | Current user, tenant, roles | OIDC |
| `GET /v1/repositories` | List tenant repositories | Membership + repo access |
| `POST /v1/repositories` | Register authorized installation repo | Maintainer/admin |
| `POST /v1/issues` | Create issue (github/sentry/manual) | Developer+ |
| `POST /v1/issues/{issue_id}/runs` | Start investigation (`Idempotency-Key`) | Developer+ |
| `GET /v1/runs/{run_id}` | Status + report | Authorized tenant member |
| `GET /v1/runs/{run_id}/events` | SSE status stream | Authorized tenant member |
| `GET /v1/runs/{run_id}/diff` | Approved-scope diff artifact | Authorized tenant member |
| `GET /v1/approvals/{approval_id}` | Read approval summary | Approver/requester |
| `POST /v1/approvals/{approval_id}/decision` | Approve/reject/request-changes | Required role; revalidated |
| `POST /v1/runs/{run_id}/cancel` | Cancel uncompleted run | Requester/maintainer/admin |
| `GET /v1/usage` | Tenant usage/cost counters | Owner/admin |

## Semantics
- **Idempotency**: `POST /v1/issues/{id}/runs` requires `Idempotency-Key`; duplicates return the original run ID (no duplicate work).
- **Async**: run creation returns `202` with a run ID; progress via SSE.
- **Approvals**: decision endpoint verifies current membership + repo-maintainer authority, records an immutable decision, and is CSRF-protected + idempotent; the browser never calls GitHub directly.
- **Errors**: stable codes (e.g., `repository_not_authorized`); `retryable` flag; no cross-tenant existence disclosure.
- **Notifications**: pending approvals also delivered by email + signed webhook (best-effort; never blocks the decision).

## Report object (GET /v1/runs/{run_id})
Versioned `InvestigationReport` (`schema_version "1.0"`) with: run/issue/repository IDs, pinned base SHA, status, summary, `claims[]` (each `classification` ∈ observed|reproduced|validated|hypothesis|unverified + `evidence_ids`), root cause, reproduction, patch (diff hash, changed paths), tests, checks (within_scope, secrets_detected, protected_paths_changed), limitations, usage/cost, and `pr` (or null).