# Phase 1 Data Model: PatchPilot MVP

Derived from `docs/architecture.md` §3. All tenant tables use `PRIMARY KEY (tenant_id, id)`, composite FKs include `tenant_id`, runtime roles are `NOBYPASSRLS`, and every query sets `app.tenant_id` via `SET LOCAL`. Schemas: `app` (data), `graph_state` (LangGraph checkpoints), `app_private`.

## Entities

### Tenant & identity
- **tenants**: `id`, `name`, `status(active|suspended|deletion_pending|deleted)`, timestamps, `deleted_at`.
- **app_users** (global): `id`, `oidc_issuer`, `oidc_subject`, `email`, `display_name`; `UNIQUE(oidc_issuer, oidc_subject)`.
- **tenant_memberships**: `(tenant_id, user_id)`, `role(owner|admin|maintainer|developer|viewer)`, `status`; `PK(tenant_id, user_id)`.

### Connections & repositories
- **external_connections**: `provider(github_app|sentry)`, `external_account_id`, `encrypted_credentials bytea`, `encryption_key_ref`, `granted_scopes[]`, `status`; `UNIQUE(tenant_id, provider, external_account_id)`.
- **repositories**: `provider_repo_id`, `owner_name`, `repo_name`, `full_name`, `default_branch`, `status`, `last_indexed_commit_sha`, `repository_policy jsonb`; `UNIQUE(tenant_id, provider_repo_id)`, `UNIQUE(tenant_id, full_name)`; FK `(tenant_id, connection_id)`.

### Intake & runs
- **issues**: `repository_id`, `source_type(github_issue|sentry_event|manual_report)`, `external_ref`, `title`, `description_redacted`, `source_payload_redacted`, `status`; `UNIQUE(tenant_id, repository_id, source_type, external_ref)`.
- **agent_runs**: `issue_id`, `requested_by`, `base_commit_sha`, `target_branch`, `status(15 states)`, `idempotency_key`, `request_hash`, `max_cost_usd(≤5.00)`, `actual_cost_usd`, `tool_call_count`, `repair_attempt_count(0..2)`; `UNIQUE(tenant_id, requested_by, idempotency_key)`.
- **agent_threads**: `run_id`, `graph_thread_id`, `checkpoint_namespace`, `status`; `UNIQUE(tenant_id, run_id)`, `UNIQUE(graph_thread_id)`.

### Approvals & grants
- **task_grants** (Tier-2): `run_id`, `repository_id`, `grant_payload`, `payload_hash`, `allowed_paths`, `command_profile_ids[]`, `max_runtime_seconds(60..900)`, `max_memory_mib(1024..8192)`, `max_cpu_cores(≤4)`, `max_cost_usd(≤5)`, `approved_by/at`, `expires_at`, `revoked_at`; `CHECK(expires_at > approved_at)`.
- **approvals** (Tier-2/3): `run_id`, `action_type(tier2_execution_grant|publish_github_pr|material_cost|scope_expansion)`, `action_payload`, `payload_hash`, `tool_manifest_hash`, `status(pending|approved|rejected|changes_requested|expired|invalidated)`, `requested_by`, `decided_by`, `expires_at`.

> **Authoritative source**: `task_grants` holds the Tier-2 execution envelope (paths, profiles, limits, cost, expiry); the `approvals` row with `action_type = tier2_execution_grant` is the decision/audit record that references it. The grant envelope is not duplicated in `approvals`.

### Retrieval & evidence
- **repository_documents**: `repository_id`, `source_type(code|documentation|issue|commit|sentry)`, `commit_sha`, `source_key`, `path`, `language`, `symbol_name`, `content_hash`, `byte_size`, `indexing_status(pending|indexed|skipped|failed)`; `UNIQUE(tenant_id, repository_id, commit_sha, source_key)`.
- **retrieval_chunks**: `document_id`, `commit_sha`, `chunk_index`, `line_start/end`, `content`, `search_vector tsvector` (labelled `postgres_fts` fallback), `embedding vector(1536)`, `embedding_model/revision`; `PK(id)` + `UNIQUE(tenant_id, id)`; `UNIQUE(tenant_id, document_id, chunk_index)`; HNSW (vector) + `pg_search` BM25 indexes.

### Operations & audit
- **outbox_events**: `aggregate_type/id`, `event_type`, `idempotency_key`, `status(pending|processing|published|failed|dead_letter)`, `attempt_count(≤20)`, `available_at`; `UNIQUE(tenant_id, idempotency_key)`.
- **artifacts**: `artifact_type(diff|test_log|test_report|investigation_report|sandbox_bundle|trace_export)`, `object_key`, `content_hash`, `retention_until`; `UNIQUE(tenant_id, object_key)`.
- **tool_invocations**: `tool_name/version`, `tool_manifest_hash`, `tier(0..3)`, `input_hash`, `output_hash`, `status`, `authorization_scope[]`, `provider_request_id`.
- **usage_events**: `provider`, `model_id`, `event_type(generation|embedding|reranking|sandbox_compute|external_ci)`, tokens, `amount_usd`.
- **audit_events**: append-only hash-chained (`previous_event_hash`, `event_hash`), `action`, `entity_type/id`, `tier`, hashes, `metadata_redacted`.

## Invariants & rules
- Tenant isolation: app filter + RLS; missing `app.tenant_id` → zero rows / writes rejected.
- Idempotency: run creation by `(tenant_id, requested_by, idempotency_key)` + request hash; outbox by `(tenant_id, idempotency_key)`.
- Bounded budgets: `max_cost_usd ≤ 5.00`, `repair_attempt_count ≤ 2`, runtime/memory/cpu ceilings.
- Approval integrity: payload hash + manifest hash + single-use; base-SHA/diff change invalidates.
- Retention (defaults): raw webhooks 7 d; redacted context 90 d; chunks while connected (disconnect ≤ 24 h); checkpoints terminal + 30 d; sandbox hard TTL 24 h; artifacts 30 d; audit 1 y.
- Migrations append-only once shared; every new tenant table gets RLS + FK coverage.