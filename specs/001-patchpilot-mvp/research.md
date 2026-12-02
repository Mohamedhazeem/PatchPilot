# Phase 0 Research: PatchPilot MVP

Decisions resolve every `NEEDS CLARIFICATION` and pin the technical approach. Format: Decision / Rationale / Alternatives.

## R1. Sandbox isolation — gVisor container
- **Decision**: Ephemeral, rootless OCI container with gVisor (userspace kernel) as the isolation boundary; read-only base, single scoped workspace, default-deny network, resource limits, no secrets.
- **Rationale**: Strong isolation for untrusted tenant code without microVM ops cost; matches the spec's rootless-OCI wording; gVisor blocks most host-kernel escapes.
- **Alternatives**: Firecracker/Kata microVM (stronger, heavier, slower cold start — deferred); hosted sandbox (external dependency + data-boundary review — rejected for MVP).

## R2. Approval TTL
- **Decision**: Tier-2 task grants expire after 24 h; Tier-3 publication approvals after 7 days; `expires_at > approved_at` enforced in DB.
- **Rationale**: Bounds elevated scope while spanning a weekend (Mon→Wed resume); stored in `task_grants`/`approvals`.
- **Alternatives**: 24 h for both (weekend lapse); 30 days (weak bound).

## R3. Concurrency model
- **Decision**: Multiple concurrent runs may target the same repository; each gets an isolated workspace and a distinct `patchpilot/*` branch; a base-branch move invalidates other runs' approvals.
- **Rationale**: Higher throughput; correctness preserved by per-run isolation + base-SHA recheck at publish.
- **Alternatives**: Serialize per repo (simpler, lower throughput); serialize per repo+base (partial).

## R4. Approver notification
- **Decision**: Surface pending approvals in-app and deliver via email and signed webhook; delivery is best-effort and never blocks or duplicates the decision.
- **Rationale**: Timely human response across channels without coupling the approval to delivery success.
- **Alternatives**: In-app only (missed approvals); single channel (less robust).

## R5. Indexing size limits
- **Decision**: Configurable limits, default max repo 10 GB and max per-file 50 MB; larger files skipped and recorded in `repository_documents.indexing_status`.
- **Rationale**: Bounds indexing cost, storage, and retrieval latency; tenant-configurable.
- **Alternatives**: Fixed 2 GB/1 MB (may exclude legitimate files); 5 GB/5 MB (heavier).

## R6. Storage & retrieval
- **Decision**: PostgreSQL 18.7 with `app` + `graph_state` schemas; pgvector 0.8.7 HNSW dense index; ParadeDB `pg_search` 0.27.1 BM25; Reciprocal Rank Fusion (k=60) over dense top-30 + BM25 top-30; pinned cross-encoder rerank of top-30; return ≤ 20 (default 8). `tsvector` GIN only as labelled `postgres_fts` degraded fallback.
- **Rationale**: True BM25 in Postgres with tenant/repo/commit filtering; hybrid beats single-mode (verified in eval).
- **Alternatives**: `tsvector`-only (fails BM25 acceptance); external search service (extra dependency, AGPL avoided but ops cost).

## R7. Tenancy enforcement
- **Decision**: App repositories always append `tenant_id = :tenant_id` AND set `app.tenant_id` via `SET LOCAL` in the same transaction; RLS + FORCE RLS with `NOBYPASSRLS` runtime roles; composite FKs include `tenant_id`.
- **Rationale**: Defense in depth; missing tenant context fails closed; application filter holds even if RLS is disabled in a fixture.
- **Alternatives**: RLS-only (single point of failure); app-only (no DB backstop).

## R8. Durable approvals & checkpoints
- **Decision**: LangGraph `AsyncPostgresSaver` checkpoints + application `approvals`/`task_grants` rows; server-generated `thread_id` bound in `agent_threads`; public APIs take run IDs only; outbox with idempotency for external writes.
- **Rationale**: Survives restart; no duplicate side effects; clients cannot forge thread/checkpoint IDs.
- **Alternatives**: In-memory saver (prod-unsafe); client-supplied thread IDs (unsafe).

## R9. Model gateway & fallback
- **Decision**: `ModelGateway` records provider/model/effort/tokens/cost/request ID; primary `gpt-6.2-sol` (OpenAI Responses), fallback `claude-sonnet-5-5` (Anthropic Messages) only for transient/format failures — never to evade a policy refusal; embeddings fixed 1536-dim with stored revision.
- **Rationale**: Provider diversity + full state preservation across switch; policy refusals never bypassed.
- **Alternatives**: Single provider (no fallback); fallback on authorization errors (security failure).

## R10. Tool execution & safety
- **Decision**: Typed `command_profile_id` allowlist (no shell strings, no `shell=True`); structured unified-diff parser verifying base SHA, scope, size, diff hash; path canonicalization rejecting traversal/symlink escape; no merge/approve/deploy tools in the manifest.
- **Rationale**: Deterministic, non-injectable execution; scope and safety enforced server-side.
- **Alternatives**: Free-form shell (prohibited); string command args (injection risk).

## R11. Engineering standards
- **Decision**: Hexagonal dependency direction (`presentation/adapters → application → domain`; `infrastructure → ports`); small single-purpose files (< 300 lines); composition over inheritance; patterns (Repository, Port/Adapter, Strategy, Factory) only with ≥ 2 real use cases; bounded collections, indexed lookups, async I/O, timeouts, idempotent retries.
- **Rationale**: Constitution §Engineering Standards; testability and safe evolution.
- **Alternatives**: Layered/framework-coupled domain (rejected); speculative frameworks (YAGNI).

## R12. Portfolio/demo (presentation only)
- **Decision**: README leads with the problem and three measured headline metrics (issue-resolution rate, citation precision, Tier-3 blocking); demo uses a seeded synthetic fixture and measured results only.
- **Rationale**: `docs/portfolio.md` guidance; no invented metrics.
- **Alternatives**: Marketing claims without measurement (prohibited).