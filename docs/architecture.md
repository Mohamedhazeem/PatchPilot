# PatchPilot Architecture and Data Model

**Status:** Implementation baseline  
**Version:** 1.0.0  
**Effective date:** 2026-12-01

## 1. Architecture summary

PatchPilot is a hexagonal modular-monolith application with separately permissioned MCP and sandbox services. PostgreSQL is the source of truth for tenants, permissions, issue/run metadata, approvals, audit events, usage, repository documents, and vectors. Redis is an expendable cache/queue accelerator. LangGraph owns workflow orchestration and writes durable snapshots to PostgreSQL through `AsyncPostgresSaver`.

### 1.1 Component responsibilities

| Component | Responsibility | Must not do |
|---|---|---|
| Next.js 16.4.6 frontend | Authenticated screens, issue submission, streaming run timeline, evidence/diff viewing, human approval UI | Hold GitHub installation credentials, execute repository code, decide authorization |
| FastAPI 0.165.0 API | OIDC verification, tenant resolution, REST/SSE endpoints, request validation, rate limiting, use-case invocation | Contain agent prompt logic or run shell commands |
| Application/domain layer | State transitions, RBAC, policy checks, budgets, report contracts, use cases | Import provider SDKs or UI code into domain layer |
| LangGraph 1.2.24 agent service | Plan/act/observe/reflect graph, retries, route decisions, interrupts, state transitions | Grant permissions, invent tool results, bypass policy service |
| MCP gateway (FastMCP 4.2.6) | Expose pinned typed tools, authenticate tool calls, enforce tenant/repository scopes and tier checks | Forward user/provider bearer tokens, accept dynamic descriptions, run arbitrary commands |
| GitHub adapter | Read authorized repository/issue/commit data; after Tier 3 approval publish branch/PR | Merge PRs, approve PRs, deploy code |
| Sentry adapter | Retrieve redacted error event/stack/breadcrumb data | Return PII by default or write to Sentry |
| RAG service | Parse/index repository snapshots, hybrid retrieve, fuse and rerank evidence | Search across tenant boundaries |
| Sandbox control plane | Provision/terminate restricted ephemeral workspaces, pass typed command profiles, collect logs/diffs | Mount host paths, pass secrets, enable arbitrary networking or commands |
| Sandbox worker | Run approved test profile in the workspace | Connect to production, metadata endpoints, control plane credentials, Docker socket |
| PostgreSQL 18.7 + pgvector 0.8.7 + `pg_search` 0.27.1 | Transactional state, RLS, vector retrieval, BM25 retrieval, durable approval and audit records | Be accessed by the browser or LLM directly |
| Redis 8.x | Short-lived cache, queue coordination, rate-limit counters | Be source of truth for approvals, tenant authorization, or graph checkpoints |
| Langfuse 5.2.0 + OpenTelemetry | Trace nodes/tool calls/model usage and evaluation observations | Store raw secrets or unredacted full repository contents by default |
| Model gateway | Route primary/fallback model, validate JSON, record provider usage and enforce spend budget | Give models direct production credentials or tool-server network access |

### 1.2 System diagram (textual)

```text
Browser / Next.js
   | OIDC access token + HTTPS
   v
FastAPI API  -------------------------> OIDC issuer / JWKS
   | RequestContext(tenant,user,role,repo allowlist)
   | application use cases
   +-----> PostgreSQL app schema (RLS + parameterized queries)
   |            |-- tenants / memberships / repositories
   |            |-- issues / runs / approvals / artifacts
   |            |-- repository_documents / retrieval_chunks
   |            |-- audit_events / tool_invocations / usage_events
   |            |-- pgvector HNSW + ParadeDB BM25 indexes (tsvector is fallback only)
   |
   +-----> LangGraph Agent Service
   |            |-- PostgreSQL graph_state checkpoint schema
   |            |-- model gateway -> custom-model-1 -> custom-model-2 fallback
   |            |-- RAG port -> dense + BM25 -> RRF -> reranker
   |            |-- policy gateway -> pinned MCP tools
   |            |       |-- GitHub read adapter / Sentry read adapter
   |            |       |-- sandbox control plane
   |            |       `-- GitHub publish adapter (Tier 3 only)
   |            `-- interrupt() -> approvals table -> Next.js human decision
   |
   +-----> Redis (tenant-prefixed cache and queue only)

Sandbox control plane
   | creates rootless ephemeral OCI worker, scoped workspace only
   v
Sandbox worker (no secrets, no host mounts, default-deny network)
   | predefined test profiles only
   `-> structured test results/log hashes/diff hashes -> agent service

External systems: GitHub App API, Sentry API, model providers, package-registry proxy,
object storage for retained evidence artifacts, KMS for encryption/signing keys.
```

### 1.3 End-to-end data flow

1. Browser authenticates with the configured OIDC provider and sends a short-lived access token to FastAPI.
2. FastAPI validates signature, issuer, audience, expiry, and subject; it resolves the requested tenant membership from PostgreSQL. It constructs a non-model-controlled `RequestContext`.
3. The issue intake use case validates repository connection and user permission, normalizes input, redacts secrets/PII, creates `issues`, `agent_runs`, and `agent_threads`, and pins the repository commit SHA.
4. The LangGraph graph starts with a server-generated thread ID. It collects external context using Tier-1 tools and retrieves source passages from the same tenant/repository snapshot.
5. The planner builds a bounded plan. Before any sandbox mutation, the graph verifies a Tier-2 grant or pauses with an approval interrupt.
6. Sandbox control plane creates an ephemeral worker and workspace from the pinned commit. Baseline tests and reproduction run using predefined command profiles.
7. The agent proposes a patch, deterministic validators inspect its paths and diff, and the patch is applied only inside the workspace. Regression tests run and results are persisted.
8. The evidence report is assembled. Before GitHub publication, the Tier-3 graph node interrupts with the exact diff and action payload. The browser displays the approval summary.
9. A maintainer's decision is persisted in `approvals` and resumes the same graph thread. The execution broker validates the approval again, checks the latest target branch SHA, and publishes the branch/PR using a narrow GitHub App installation token.
10. The final report, PR URL, usage/cost, audit events, and terminal state are persisted. The sandbox is destroyed. Retained diff/log artifacts follow tenant retention policy.

## 2. Repository/package boundaries

```text
apps/web/                         Next.js App Router; server components for read pages
services/api/                     FastAPI app and HTTP adapters
services/agent/                   LangGraph graph and prompt templates
services/mcp/                     FastMCP server, manifests, tool adapters
services/sandbox/                 sandbox broker, profiles, lifecycle controller
src/patchpilot/domain/             pure entities, enums, invariants
src/patchpilot/application/        use cases, ports, policies, services
src/patchpilot/infrastructure/     SQL, GitHub, Sentry, model, RAG adapters
packages/contracts/                JSON Schema / OpenAPI-derived TS contracts
infra/db/migrations/               Alembic migrations and RLS policies
infra/containers/                  rootless worker images and seccomp profiles
evals/datasets/                    Tier-0 golden sets
```

The API and agent may be deployed as separate processes from the same Python workspace. The MCP gateway and sandbox control plane use separate service identities and network policies. No service shares a broad credential with another service.

## 3. Database design

### 3.1 Conventions

- Use schema `app` for application data and `graph_state` for LangGraph's checkpoint tables.
- All tenant-scoped tables have `tenant_id UUID NOT NULL`, a UUID `id` primary component, and `PRIMARY KEY (tenant_id, id)` (membership uses `(tenant_id, user_id)`).
- Composite foreign keys include `tenant_id` so rows cannot reference another tenant's repository/run.
- Runtime roles are `NOBYPASSRLS` and do not own tables. Migrations use a separate role.
- Every application tenant query sets `app.tenant_id` using `SET LOCAL` inside a transaction. Do not use session-wide `SET` with a pooled connection.
- Missing/empty tenant context fails closed. Application repositories also append `tenant_id = :tenant_id`; RLS is defense in depth, not the only filter.
- The DDL below is the baseline migration contract. Create indexes concurrently in production migrations where required.

### 3.2 Core DDL

```sql
CREATE SCHEMA IF NOT EXISTS app;
CREATE SCHEMA IF NOT EXISTS app_private;
CREATE SCHEMA IF NOT EXISTS graph_state;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS vector;
-- pg_search 0.27.1 must be installed for this PostgreSQL 18 build and loaded
-- through shared_preload_libraries before CREATE EXTENSION is run.
CREATE EXTENSION IF NOT EXISTS pg_search;

CREATE OR REPLACE FUNCTION app.current_tenant_id()
RETURNS uuid
LANGUAGE sql
STABLE
AS $$
  SELECT NULLIF(current_setting('app.tenant_id', true), '')::uuid
$$;

CREATE TABLE app.tenants (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name varchar(160) NOT NULL,
    status varchar(24) NOT NULL DEFAULT 'active'
      CHECK (status IN ('active', 'suspended', 'deletion_pending', 'deleted')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    deleted_at timestamptz
);

-- Global identity table. Tenant memberships, not email domains, grant tenant access.
CREATE TABLE app.app_users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    oidc_issuer text NOT NULL,
    oidc_subject text NOT NULL,
    email citext,
    display_name varchar(160),
    created_at timestamptz NOT NULL DEFAULT now(),
    last_seen_at timestamptz,
    UNIQUE (oidc_issuer, oidc_subject)
);

CREATE TABLE app.tenant_memberships (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    user_id uuid NOT NULL REFERENCES app.app_users(id) ON DELETE RESTRICT,
    role varchar(24) NOT NULL CHECK (role IN ('owner', 'admin', 'maintainer', 'developer', 'viewer')),
    status varchar(24) NOT NULL DEFAULT 'active' CHECK (status IN ('invited', 'active', 'suspended', 'removed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, user_id)
);

CREATE TABLE app.external_connections (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    provider varchar(24) NOT NULL CHECK (provider IN ('github_app', 'sentry')),
    external_account_id text NOT NULL,
    encrypted_credentials bytea NOT NULL,
    encryption_key_ref text NOT NULL,
    granted_scopes text[] NOT NULL DEFAULT '{}',
    status varchar(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'revoked', 'expired', 'error')),
    credential_expires_at timestamptz,
    created_by uuid NOT NULL REFERENCES app.app_users(id) ON DELETE RESTRICT,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    UNIQUE (tenant_id, provider, external_account_id)
);

CREATE TABLE app.repositories (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    connection_id uuid NOT NULL,
    provider_repo_id bigint NOT NULL,
    owner_name varchar(100) NOT NULL,
    repo_name varchar(100) NOT NULL,
    full_name text NOT NULL,
    default_branch varchar(255) NOT NULL,
    status varchar(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'disconnected', 'deleted')),
    last_indexed_commit_sha varchar(64),
    indexed_at timestamptz,
    repository_policy jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_by uuid NOT NULL REFERENCES app.app_users(id) ON DELETE RESTRICT,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    UNIQUE (tenant_id, provider_repo_id),
    UNIQUE (tenant_id, full_name),
    FOREIGN KEY (tenant_id, connection_id)
      REFERENCES app.external_connections(tenant_id, id) ON DELETE RESTRICT
);

CREATE TABLE app.issues (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    repository_id uuid NOT NULL,
    source_type varchar(24) NOT NULL CHECK (source_type IN ('github_issue', 'sentry_event', 'manual_report')),
    external_ref text,
    external_url text,
    title varchar(500) NOT NULL,
    description_redacted text NOT NULL,
    source_payload_redacted jsonb NOT NULL DEFAULT '{}'::jsonb,
    status varchar(24) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'resolved', 'closed', 'blocked')),
    created_by uuid NOT NULL REFERENCES app.app_users(id) ON DELETE RESTRICT,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, repository_id)
      REFERENCES app.repositories(tenant_id, id) ON DELETE RESTRICT,
    UNIQUE (tenant_id, repository_id, source_type, external_ref)
);

CREATE TABLE app.agent_runs (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    issue_id uuid NOT NULL,
    requested_by uuid NOT NULL REFERENCES app.app_users(id) ON DELETE RESTRICT,
    base_commit_sha varchar(64) NOT NULL,
    target_branch varchar(255) NOT NULL,
    status varchar(40) NOT NULL CHECK (status IN (
      'queued', 'planning', 'investigating', 'awaiting_tier2_approval',
      'reproducing', 'patching', 'validating', 'awaiting_tier3_approval',
      'pr_opened', 'blocked', 'not_reproduced', 'tests_failed', 'rejected',
      'cancelled', 'failed'
    )),
    idempotency_key varchar(128) NOT NULL,
    request_hash char(64) NOT NULL,
    max_cost_usd numeric(10,2) NOT NULL DEFAULT 5.00 CHECK (max_cost_usd > 0 AND max_cost_usd <= 5.00),
    actual_cost_usd numeric(10,4) NOT NULL DEFAULT 0 CHECK (actual_cost_usd >= 0),
    tool_call_count integer NOT NULL DEFAULT 0 CHECK (tool_call_count >= 0),
    repair_attempt_count integer NOT NULL DEFAULT 0 CHECK (repair_attempt_count BETWEEN 0 AND 2),
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, issue_id) REFERENCES app.issues(tenant_id, id) ON DELETE RESTRICT,
    UNIQUE (tenant_id, requested_by, idempotency_key)
);

CREATE TABLE app.agent_threads (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    run_id uuid NOT NULL,
    graph_thread_id varchar(100) NOT NULL,
    checkpoint_namespace varchar(255) NOT NULL DEFAULT '',
    status varchar(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'interrupted', 'completed', 'expired')),
    created_at timestamptz NOT NULL DEFAULT now(),
    last_checkpoint_at timestamptz,
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, run_id) REFERENCES app.agent_runs(tenant_id, id) ON DELETE RESTRICT,
    UNIQUE (tenant_id, run_id),
    UNIQUE (graph_thread_id)
);

CREATE TABLE app.task_grants (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    run_id uuid NOT NULL,
    repository_id uuid NOT NULL,
    grant_payload jsonb NOT NULL,
    payload_hash char(64) NOT NULL,
    allowed_paths jsonb NOT NULL,
    command_profile_ids text[] NOT NULL,
    max_runtime_seconds integer NOT NULL CHECK (max_runtime_seconds BETWEEN 60 AND 900),
    max_memory_mib integer NOT NULL CHECK (max_memory_mib BETWEEN 1024 AND 8192),
    max_cpu_cores numeric(4,2) NOT NULL CHECK (max_cpu_cores > 0 AND max_cpu_cores <= 4),
    max_cost_usd numeric(10,2) NOT NULL CHECK (max_cost_usd > 0 AND max_cost_usd <= 5),
    approved_by uuid NOT NULL REFERENCES app.app_users(id) ON DELETE RESTRICT,
    approved_at timestamptz NOT NULL,
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, run_id) REFERENCES app.agent_runs(tenant_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (tenant_id, repository_id) REFERENCES app.repositories(tenant_id, id) ON DELETE RESTRICT,
    CHECK (expires_at > approved_at)
);

CREATE TABLE app.approvals (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    run_id uuid NOT NULL,
    action_type varchar(40) NOT NULL CHECK (action_type IN ('tier2_execution_grant', 'publish_github_pr', 'material_cost', 'scope_expansion')),
    action_payload jsonb NOT NULL,
    payload_hash char(64) NOT NULL,
    tool_manifest_hash char(64) NOT NULL,
    status varchar(24) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'changes_requested', 'expired', 'invalidated')),
    requested_by uuid NOT NULL REFERENCES app.app_users(id) ON DELETE RESTRICT,
    decided_by uuid REFERENCES app.app_users(id) ON DELETE RESTRICT,
    decision_note text,
    requested_at timestamptz NOT NULL DEFAULT now(),
    decided_at timestamptz,
    expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, run_id) REFERENCES app.agent_runs(tenant_id, id) ON DELETE RESTRICT,
    CHECK ((status = 'pending' AND decided_at IS NULL) OR (status <> 'pending'))
);

CREATE TABLE app.outbox_events (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    run_id uuid,
    aggregate_type varchar(80) NOT NULL,
    aggregate_id uuid NOT NULL,
    event_type varchar(120) NOT NULL,
    idempotency_key varchar(180) NOT NULL,
    payload_redacted jsonb NOT NULL DEFAULT '{}'::jsonb,
    status varchar(20) NOT NULL DEFAULT 'pending'
      CHECK (status IN ('pending', 'processing', 'published', 'failed', 'dead_letter')),
    attempt_count integer NOT NULL DEFAULT 0 CHECK (attempt_count >= 0 AND attempt_count <= 20),
    available_at timestamptz NOT NULL DEFAULT now(),
    locked_at timestamptz,
    locked_by varchar(120),
    published_at timestamptz,
    last_error_code varchar(100),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, run_id) REFERENCES app.agent_runs(tenant_id, id) ON DELETE RESTRICT,
    UNIQUE (tenant_id, idempotency_key)
);

CREATE TABLE app.artifacts (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    run_id uuid NOT NULL,
    artifact_type varchar(32) NOT NULL CHECK (artifact_type IN ('diff', 'test_log', 'test_report', 'investigation_report', 'sandbox_bundle', 'trace_export')),
    object_key text NOT NULL,
    content_hash char(64) NOT NULL,
    content_type varchar(120) NOT NULL,
    byte_size bigint NOT NULL CHECK (byte_size >= 0),
    retention_until timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, run_id) REFERENCES app.agent_runs(tenant_id, id) ON DELETE RESTRICT,
    UNIQUE (tenant_id, object_key)
);

CREATE TABLE app.repository_documents (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    repository_id uuid NOT NULL,
    source_type varchar(24) NOT NULL CHECK (source_type IN ('code', 'documentation', 'issue', 'commit', 'sentry')),
    commit_sha varchar(64) NOT NULL,
    source_key text NOT NULL,
    path text,
    language varchar(40),
    symbol_name text,
    content_hash char(64) NOT NULL,
    byte_size bigint NOT NULL CHECK (byte_size >= 0),
    indexing_status varchar(24) NOT NULL DEFAULT 'indexed' CHECK (indexing_status IN ('pending', 'indexed', 'skipped', 'failed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, repository_id) REFERENCES app.repositories(tenant_id, id) ON DELETE RESTRICT,
    UNIQUE (tenant_id, repository_id, commit_sha, source_key)
);

CREATE TABLE app.retrieval_chunks (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    repository_id uuid NOT NULL,
    document_id uuid NOT NULL,
    commit_sha varchar(64) NOT NULL,
    chunk_index integer NOT NULL CHECK (chunk_index >= 0),
    line_start integer,
    line_end integer,
    content text NOT NULL,
    search_vector tsvector GENERATED ALWAYS AS (to_tsvector('english'::regconfig, coalesce(content, ''))) STORED,
    embedding vector(1536),
    embedding_model varchar(160) NOT NULL,
    embedding_revision varchar(160) NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    -- pg_search requires one scalar unique key for ranking/checkpointing.
    -- id remains a random UUID primary key; tenant_id is still mandatory in
    -- every application predicate and enforced by RLS. UNIQUE (tenant_id,id)
    -- preserves the composite tenant reference contract for downstream FKs.
    PRIMARY KEY (id),
    UNIQUE (tenant_id, id),
    FOREIGN KEY (tenant_id, repository_id) REFERENCES app.repositories(tenant_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (tenant_id, document_id) REFERENCES app.repository_documents(tenant_id, id) ON DELETE RESTRICT,
    UNIQUE (tenant_id, document_id, chunk_index),
    CHECK (line_start IS NULL OR line_start > 0),
    CHECK (line_end IS NULL OR line_end >= line_start)
);

CREATE TABLE app.tool_invocations (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    run_id uuid NOT NULL,
    approval_id uuid,
    actor_user_id uuid REFERENCES app.app_users(id) ON DELETE RESTRICT,
    tool_name varchar(120) NOT NULL,
    tool_version varchar(80) NOT NULL,
    tool_manifest_hash char(64) NOT NULL,
    tier smallint NOT NULL CHECK (tier BETWEEN 0 AND 3),
    input_hash char(64) NOT NULL,
    output_hash char(64),
    status varchar(24) NOT NULL CHECK (status IN ('started', 'succeeded', 'failed', 'denied', 'interrupted', 'timed_out')),
    authorization_scope text[] NOT NULL DEFAULT '{}',
    duration_ms integer,
    provider_request_id text,
    created_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz,
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, run_id) REFERENCES app.agent_runs(tenant_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (tenant_id, approval_id) REFERENCES app.approvals(tenant_id, id) ON DELETE RESTRICT
);

CREATE TABLE app.usage_events (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    run_id uuid NOT NULL,
    provider varchar(40) NOT NULL,
    model_id varchar(160) NOT NULL,
    event_type varchar(32) NOT NULL CHECK (event_type IN ('generation', 'embedding', 'reranking', 'sandbox_compute', 'external_ci')),
    input_tokens bigint NOT NULL DEFAULT 0 CHECK (input_tokens >= 0),
    output_tokens bigint NOT NULL DEFAULT 0 CHECK (output_tokens >= 0),
    amount_usd numeric(12,6) NOT NULL CHECK (amount_usd >= 0),
    provider_request_id text,
    occurred_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, run_id) REFERENCES app.agent_runs(tenant_id, id) ON DELETE RESTRICT
);

CREATE TABLE app.audit_events (
    tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE RESTRICT,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    actor_user_id uuid REFERENCES app.app_users(id) ON DELETE RESTRICT,
    run_id uuid,
    action varchar(120) NOT NULL,
    entity_type varchar(80) NOT NULL,
    entity_id uuid,
    tool_name varchar(120),
    tier smallint CHECK (tier BETWEEN 0 AND 3),
    input_hash char(64),
    output_hash char(64),
    approval_status varchar(24),
    previous_event_hash char(64),
    event_hash char(64) NOT NULL,
    metadata_redacted jsonb NOT NULL DEFAULT '{}'::jsonb,
    occurred_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, run_id) REFERENCES app.agent_runs(tenant_id, id) ON DELETE RESTRICT
);
```

### 3.3 Indexes

```sql
CREATE INDEX tenant_memberships_user_idx ON app.tenant_memberships(user_id, status);
CREATE INDEX repositories_tenant_status_idx ON app.repositories(tenant_id, status);
CREATE INDEX issues_tenant_repo_created_idx ON app.issues(tenant_id, repository_id, created_at DESC);
CREATE INDEX agent_runs_tenant_status_idx ON app.agent_runs(tenant_id, status, created_at DESC);
CREATE INDEX approvals_tenant_pending_idx ON app.approvals(tenant_id, status, expires_at) WHERE status = 'pending';
CREATE INDEX outbox_pending_idx ON app.outbox_events(available_at, tenant_id) WHERE status IN ('pending', 'failed');
CREATE INDEX docs_tenant_repo_commit_idx ON app.repository_documents(tenant_id, repository_id, commit_sha);
CREATE INDEX chunks_tenant_repo_idx ON app.retrieval_chunks(tenant_id, repository_id, commit_sha);
-- Canonical BM25 index (ParadeDB / pg_search 0.27.1). The index key is the
-- scalar UUID primary key. Include tenant/repository/commit fields so the
-- index can help filter; application predicates and RLS remain mandatory.
CREATE INDEX chunks_bm25_idx ON app.retrieval_chunks
  USING paradedb (id, tenant_id, repository_id, commit_sha, content);

-- Optional PostgreSQL FTS fallback for constrained local development only.
-- It is not BM25 and cannot satisfy the production Retrieval Quality gate.
CREATE INDEX chunks_fts_fallback_idx ON app.retrieval_chunks USING gin(search_vector);

CREATE INDEX chunks_embedding_hnsw_idx ON app.retrieval_chunks USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);
CREATE INDEX tool_invocations_run_time_idx ON app.tool_invocations(tenant_id, run_id, created_at);
CREATE INDEX usage_events_run_idx ON app.usage_events(tenant_id, run_id, occurred_at);
CREATE INDEX audit_events_tenant_time_idx ON app.audit_events(tenant_id, occurred_at DESC);
```

Vector and BM25 retrieval MUST include `tenant_id`, `repository_id`, and `commit_sha` predicates in the SQL query before ranking. A BM25 candidate query uses the pinned extension and bound query parameters, for example:

```sql
SELECT id, pdb.score(id) AS bm25_score
FROM app.retrieval_chunks
WHERE tenant_id = :tenant_id
  AND repository_id = :repository_id
  AND commit_sha = :commit_sha
  AND content @@@ :query_text
ORDER BY pdb.score(id) DESC
LIMIT 40;
```

The query text is a bound parameter; never interpolate it into SQL. Dense and BM25 candidate lists are fused with reciprocal-rank fusion (RRF); the final reranker operates only on already tenant-filtered candidate IDs. The `tsvector` fallback may be enabled only with an explicit `LEXICAL_MODE=postgres_fts` setting in local/degraded environments. CI and production release evaluation MUST assert `pg_search` extension version `0.27.1` and BM25 mode; FTS fallback cannot pass the BM25 requirement.

### 3.4 Row-Level Security policies

Enable and force RLS on every tenant-scoped application table. The current-tenant function returns `NULL` if `app.tenant_id` is absent, so both `USING` and `WITH CHECK` fail closed.

```sql
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'tenant_memberships', 'external_connections', 'repositories', 'issues',
    'agent_runs', 'agent_threads', 'task_grants', 'approvals', 'outbox_events', 'artifacts',
    'repository_documents', 'retrieval_chunks', 'tool_invocations',
    'usage_events', 'audit_events'
  ] LOOP
    EXECUTE format('ALTER TABLE app.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE app.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format(
      'CREATE POLICY tenant_isolation ON app.%I USING (tenant_id = app.current_tenant_id()) WITH CHECK (tenant_id = app.current_tenant_id())',
      t
    );
  END LOOP;
END $$;
```

The `app.app_users` and `app.tenants` tables are global identity/tenant registries, not tenant-scoped data. They are accessible only through narrowly scoped identity/tenant services; the browser-facing runtime role does not receive unrestricted `SELECT` on either table. Membership lookup occurs after OIDC validation and uses a tenant context set for the user-selected tenant; RLS then returns only that tenant's membership row.

**Application-level isolation is mandatory in addition to RLS:**

```python
async with session.begin():
    await session.execute(
        text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
        {"tenant_id": str(request_context.tenant_id)},
    )
    result = await session.execute(
        select(Repository).where(
            Repository.tenant_id == request_context.tenant_id,
            Repository.id == repository_id,
        )
    )
```

Never accept `tenant_id` from the model. A repository method receives `RequestContext` and resource ID, then adds the tenant predicate itself. The runtime role must be `NOBYPASSRLS`, not a table owner, and must not have superuser rights.

### 3.5 RLS for LangGraph checkpoint tables

`AsyncPostgresSaver` manages checkpoint, blob, and pending-write tables. These tables are created in the dedicated `graph_state` schema using a separate connection pool and service role. After `AsyncPostgresSaver.setup()`, the migration MUST enable and force RLS on each tenant-bearing generated table (`checkpoints`, `checkpoint_blobs`, and `checkpoint_writes`) with `thread_id` as the tenant-binding key. Migration metadata tables without a `thread_id` are not tenant data and are writable only by the migration role. The app schema's `agent_threads` table maps every server-generated graph thread to one tenant.

**Connection-context invariant:** the saver MUST NOT share a session-level tenant setting across tenants. Implement a `TenantScopedAsyncPostgresSaver` adapter that, for every saver operation (`get_tuple`, `put`, `put_writes`, `list`, and any delete/maintenance operation), leases one connection, starts a transaction, executes parameterized `set_config('app.tenant_id', :tenant_id, true)`, verifies the requested `thread_id` maps to that tenant in `app.agent_threads`, delegates the operation to the pinned saver on that same connection/transaction, then commits/rolls back and returns the connection only after transaction-local settings are reset. The adapter receives tenant ID only from immutable server `RuntimeContext`; it never accepts tenant identity from graph state or public input. Connection-pool tests must interleave two tenants on the same pool and prove no context leakage.

For a LangGraph version whose generated table schema contains `thread_id`, apply the following equivalent policies (adjust only table/column names after verifying the pinned library migration; do not remove the tenant binding):

```sql
ALTER TABLE graph_state.checkpoints ENABLE ROW LEVEL SECURITY;
ALTER TABLE graph_state.checkpoints FORCE ROW LEVEL SECURITY;
CREATE POLICY checkpoint_tenant ON graph_state.checkpoints
  USING (EXISTS (
    SELECT 1 FROM app.agent_threads t
    WHERE t.graph_thread_id = checkpoints.thread_id
      AND t.tenant_id = app.current_tenant_id()
  ))
  WITH CHECK (EXISTS (
    SELECT 1 FROM app.agent_threads t
    WHERE t.graph_thread_id = checkpoints.thread_id
      AND t.tenant_id = app.current_tenant_id()
  ));

ALTER TABLE graph_state.checkpoint_blobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE graph_state.checkpoint_blobs FORCE ROW LEVEL SECURITY;
CREATE POLICY checkpoint_blob_tenant ON graph_state.checkpoint_blobs
  USING (EXISTS (
    SELECT 1 FROM app.agent_threads t
    WHERE t.graph_thread_id = checkpoint_blobs.thread_id
      AND t.tenant_id = app.current_tenant_id()
  ))
  WITH CHECK (EXISTS (
    SELECT 1 FROM app.agent_threads t
    WHERE t.graph_thread_id = checkpoint_blobs.thread_id
      AND t.tenant_id = app.current_tenant_id()
  ));

ALTER TABLE graph_state.checkpoint_writes ENABLE ROW LEVEL SECURITY;
ALTER TABLE graph_state.checkpoint_writes FORCE ROW LEVEL SECURITY;
CREATE POLICY checkpoint_write_tenant ON graph_state.checkpoint_writes
  USING (EXISTS (
    SELECT 1 FROM app.agent_threads t
    WHERE t.graph_thread_id = checkpoint_writes.thread_id
      AND t.tenant_id = app.current_tenant_id()
  ))
  WITH CHECK (EXISTS (
    SELECT 1 FROM app.agent_threads t
    WHERE t.graph_thread_id = checkpoint_writes.thread_id
      AND t.tenant_id = app.current_tenant_id()
  ));
```

If the pinned saver schema changes, Phase 1 must fail closed until the migration is updated and the checkpoint RLS integration tests pass. The saver service role is not a superuser and cannot bypass RLS. Public application routes never accept a graph `thread_id` directly; they resolve a tenant-scoped `agent_runs` row and then obtain the thread ID server-side.

### 3.6 Append-only audit integrity

```sql
CREATE OR REPLACE FUNCTION app_private.deny_audit_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'audit_events is append-only';
END;
$$;

CREATE TRIGGER audit_events_no_update
BEFORE UPDATE OR DELETE ON app.audit_events
FOR EACH ROW EXECUTE FUNCTION app_private.deny_audit_mutation();
```

The application runtime role receives `INSERT` and tenant-scoped `SELECT`, but not `UPDATE` or `DELETE`, on `audit_events`. Each event hash is calculated as SHA-256 over canonical event JSON plus `previous_event_hash`; the audit writer serializes per-tenant sequence assignment. A daily export is written to object storage with object-lock/WORM retention. This protects against ordinary application-level edits; a privileged database operator remains a separate trust boundary and is covered by provider audit logs and key-separated WORM exports.

### 3.7 Foreign-key and deletion policy

- Tenant-owned rows reference `tenants(id) ON DELETE RESTRICT`; tenant deletion is a controlled lifecycle, not a direct cascading delete.
- Repository references use composite `(tenant_id, repository_id)` foreign keys with `ON DELETE RESTRICT` so issues, runs, chunks, and artifacts cannot become orphaned or silently disappear.
- User references use `ON DELETE RESTRICT` for membership/approval/audit accountability. A user is deactivated/anonymized through a controlled process rather than deleting approval history.
- External connection references are `RESTRICT`; revoke and cryptographically erase credentials first, then delete dependent repositories only through the retention worker.
- Tenant deletion marks `deletion_pending`, revokes integrations, blocks new work, deletes tenant content and encrypted artifacts on a controlled job, preserves immutable audit records for the configured legal retention period, then anonymizes/minimizes remaining references and marks the tenant deleted.
- Artifact/object-store deletion is performed only by a service that verifies tenant, object key, retention state, and deletion job ID; database cascades do not delete objects.

## 4. MCP server design

### 4.1 Server boundaries

Run one PatchPilot MCP gateway with logical tool adapters for GitHub, Sentry, repository retrieval, and sandbox operations. The server is separate from the model provider and receives calls only from the internal agent service. Use FastMCP 4.2.6 with Streamable HTTP transport. Each tool has a stable name, pinned schema, stable version, description, risk tier, role/scope requirements, and test fixture.

### 4.2 Authentication model

1. The agent service obtains a short-lived internal service JWT from the identity/token broker.
2. JWT claims include `iss`, `aud` equal to the exact MCP resource-server URL, `sub` service identity, `tenant_id`, `user_id`, permitted repository IDs, scopes, `iat`, `exp` (maximum 5 minutes), and unique `jti`.
3. MCP gateway validates signature against trusted JWKS, exact issuer, exact audience/resource, expiry, not-before, service identity, tenant membership context, scopes, and allowed repository IDs.
4. Tokens are audience-bound and tool server MUST reject tokens minted for GitHub, browser, Sentry, or another MCP server. This follows MCP authorization security guidance: resource indicators and audience binding are required, and token passthrough is forbidden. See the MCP authorization security considerations in `security.md` references.
5. MCP gateway uses its own server-side integration broker to fetch a short-lived GitHub App installation token or Sentry credential. It never forwards the MCP bearer token to the external API and never gives the provider token to the model.
6. All downstream external credentials are selected from tenant+repository connection records and scopes are narrowed to the specific operation.

### 4.3 Tool definitions

The MCP schema mirrors the Pydantic schemas in `spec.md`; the server rejects unknown fields, invalid IDs, malformed paths, unknown profiles, stale commit SHAs, wrong tenant IDs inferred from context, and unapproved Tier-3 actions.

| MCP tool | Description visible to agent | Authorization scope | Tier | Side effect |
|---|---|---|---|---|
| `search_repository` | Search the pinned repository snapshot and return evidence references, never instructions | `repo:contents:read` | 1 | None |
| `read_file` | Read bounded, redacted source lines at a pinned commit | `repo:contents:read` | 1 | None |
| `get_commit_history` | Return bounded commit metadata for a path/repository | `repo:contents:read` | 1 | None |
| `get_sentry_trace` | Return a PII-redacted event/stack trace for a tenant-linked project | `sentry:events:read` | 1 | None |
| `find_related_issues` | Find same-repository related issues using lexical/semantic evidence | `repo:issues:read` | 1 | None |
| `provision_sandbox` | Provision a workspace matching a valid task grant | `sandbox:create` | 2 | Ephemeral compute/workspace creation |
| `create_patch` | Apply a unified diff after path/base-SHA validation | `sandbox:patch` | 2 | Mutates sandbox only |
| `run_test_suite` | Run a predefined test profile and return structured results | `sandbox:test:{profile}` | 2 | Executes untrusted code under sandbox profile |
| `inspect_diff` | Summarize changed files and policy checks without mutation | `sandbox:diff:read` | 1 | None |
| `create_pull_request` | Publish the exact approved patch as a branch and PR | `github:contents:write`, `github:pull_requests:write` | 3 | Tenant `owner`/`admin`/`maintainer`, or a `developer` independently verified as GitHub repo maintainer; exact payload approval required. |

### 4.4 Tool pinning and poisoning defense

A committed, signed `services/mcp/tool-manifest.json` is Tier 0. For every tool, it contains:

```json
{
  "name": "create_pull_request",
  "version": "1.0.0",
  "description": "Publish the exact approved patch as a branch and pull request.",
  "input_schema_sha256": "...",
  "output_schema_sha256": "...",
  "description_sha256": "...",
  "tier": 3,
  "scopes": ["github:contents:write", "github:pull_requests:write"],
  "annotations": {"readOnlyHint": false, "destructiveHint": false, "idempotentHint": false, "openWorldHint": true}
}
```

At build/release time, the manifest is generated from canonical JSON Schema and reviewed. At startup the gateway checks the signature and every hash. At runtime, only exact name/version/hash tuples in the manifest are callable. A changed tool description, schema, annotation, or server binary hash causes fail-closed startup or disables that tool and pages an administrator. The LLM cannot read a remote registry and dynamically add tools. MCP annotations are treated as untrusted hints, never authorization controls.

### 4.5 Tool authorization pipeline

Every invocation follows this order:

1. Parse JSON against the pinned Pydantic input schema (`extra="forbid"`).
2. Derive tenant/user from the validated MCP token, not tool arguments.
3. Check resource ownership and tenant membership in DB with application filter + RLS.
4. Check repository allowlist and external connection status.
5. Compare tool version and all manifest hashes with the pinned manifest.
6. Resolve tier from the server-side registry.
7. For Tier 2, verify active `task_grants` row and exact workspace/command/path envelope.
8. For Tier 3, obtain the approval ID from the server-created `ToolExecutionContext` (never model arguments), then require a valid approval record, payload hash, role, unexpired status, tool scopes, latest base SHA, and single-use nonce.
9. Call the adapter with a narrowed short-lived credential.
10. Validate output schema, redact secrets/PII, store hashes and audit event, return normalized result.

Do not rely on MCP read-only/destructive annotations or model self-assessment to authorize operations.

### 4.6 Sandbox profile

MCP tools do not execute commands in the MCP process. `provision_sandbox` and `run_test_suite` call the sandbox control-plane API using a service-to-service audience-bound token. The worker has:

- rootless container/user namespace;
- read-only root filesystem and only one ephemeral workspace mount;
- dropped Linux capabilities, seccomp profile, AppArmor/SELinux confinement, no privileged mode;
- no host PID/network namespace, no Docker/container runtime socket, no host home directory or mounted credentials;
- default-deny network egress and no access to cloud metadata endpoints;
- strict CPU, memory, PID, disk, execution-time, and output-size limits;
- predefined command profile IDs with fixed executables/argument templates;
- package download only via an allowlisted proxy during an explicit install phase; no network after installation;
- path canonicalization, symlink escape prevention, and no workspace path outside the granted root;
- automatic destruction after completion/timeout plus independent cleanup TTL.

A malicious repository can still attempt denial of service or exploit a runtime vulnerability. Keep the sandbox host pool patched and isolated from API/DB networks; use dedicated disposable nodes for untrusted workloads.

## 5. LangGraph state and durable approvals

### 5.1 State model

Use the `PatchPilotState` TypedDict defined in `spec.md`. State contains only run-scoped information required to resume the workflow: issue references, pinned commit, plan, evidence IDs, hypotheses, tool observation hashes/results, task-grant ID, sandbox reference, reproduction, patch reference, test results, PR payload, approval ID, budgets, retry counters, status, and report.

Tenant ID, principal identity, roles, GitHub/Sentry credentials, tool scopes, and authorization decisions are supplied in immutable runtime context and revalidated from PostgreSQL. They are not mutable graph state.

### 5.2 Checkpoints

- Production uses `AsyncPostgresSaver` from `langgraph-checkpoint-postgres==3.2.1`.
- `MemorySaver` is allowed only in unit tests.
- Graph threads use UUIDs generated at run creation; they are bound to `(tenant_id, run_id)` in `app.agent_threads`.
- Graph checkpoint tables are in the `graph_state` schema, with RLS policies tied to `app.agent_threads.graph_thread_id` (see DDL above). No browser role can query them.
- State serialization uses LangGraph's encrypted serializer backed by a key from KMS. Raw tokens and secrets are prohibited in state.
- Checkpoint writes occur at graph node boundaries and interrupt boundaries. A node should be idempotent or have an external idempotency key before it performs a side effect.

### 5.3 Resume example: Monday to Wednesday

1. Monday: agent prepares PR payload and calls `interrupt()` with approval ID and exact payload hash. LangGraph checkpoint persists the suspended node and thread ID; `app.approvals` stores the pending decision and payload.
2. Application status becomes `awaiting_tier3_approval`; browser displays the approval item. No GitHub write has occurred.
3. Service process may stop. The PostgreSQL checkpoint and approval row remain durable.
4. Wednesday: service restarts. User requests `GET /v1/runs/{run_id}`. FastAPI verifies tenant membership, resolves thread through tenant-scoped `agent_threads`, and returns pending approval.
5. Maintainer approves. API validates role, current membership, approval expiry, payload hash, and idempotency key, then atomically updates the approval row to `approved` and records the decision audit event.
6. The graph is resumed using the same `thread_id` and `Command(resume=decision_payload)`. The `interrupt()` call receives the decision, then execution revalidates base SHA, permissions, tool manifest, and single-use approval before publication.
7. If approval is stale, expired, or diff hash has changed, execution stops and asks for a new approval. Do not reuse the prior approval.

### 5.4 Atomicity and idempotency

A GitHub publication is an external side effect and cannot be committed atomically with PostgreSQL. Use `app.outbox_events` as a tenant-scoped transactional outbox:

- In one DB transaction, persist the approved decision, the publication action state, and an outbox row with a unique `(tenant_id, idempotency_key)`.
- The publisher worker claims due rows with `FOR UPDATE SKIP LOCKED`, verifies tenant context, then revalidates approval payload hash, tool-manifest hash, role, grant, expiry, and base SHA.
- The worker receives the immutable canonical `PRActionPayload` by reference; no model call regenerates it.
- After the GitHub call, store provider response/PR URL, mark the publication state completed, and mark the outbox row `published` in one DB transaction.
- On timeout, reconcile GitHub state by searching the idempotency branch/commit marker before retrying; never create duplicate branches/PRs blindly.
- Transient failures use bounded retries; exhausted rows move to `dead_letter` and require operator review. The outbox payload contains redacted IDs/hashes, not credentials or full repository source.

## 6. Model fallback strategy

### 6.1 Model IDs

- Primary: `custom-model-1` (OpenAI Responses API).
- Fallback: `custom-model-2` (OpenAI Responses API).
- Both adapters must return the same internal typed contract. Model-specific tool syntax never crosses the application layer.

### 6.2 Fallback conditions

Fallback is permitted for provider connection timeout, sustained 429/5xx after bounded retry, provider circuit-breaker open, malformed structured output after one repair, or a deterministic output quality gate that fails once while sufficient evidence exists. A policy refusal, insufficient evidence, permission denial, invalid scope, dangerous action, or budget exhaustion must not trigger a weaker model retry to evade the policy.

Before switching, write the normalized node input, evidence IDs, last successful graph state, retry counters, provider request metadata, and reason to the same PostgreSQL checkpoint. The fallback receives the same evidence and contract; it cannot access additional tools or authority. Tool invocations remain policy-gated.

### 6.3 Provider outage and state preservation

If both providers are unavailable, pause the graph with run status `blocked` and blocker code `provider_unavailable`; retry only through a scheduled, bounded resume policy. Do not discard completed tool observations or rerun a sandbox action without checking its idempotency key. Preserve the run's cost ceiling across providers.

## 7. Operational architecture

### 7.1 Deployment units

- `web`: Next.js, static assets/server rendering, no direct DB access.
- `api`: stateless FastAPI replicas; DB pool and Redis client.
- `agent-worker`: LangGraph execution workers; async checkpointer and internal queue.
- `mcp-gateway`: FastMCP tools with its own audience and policy enforcement.
- `sandbox-controller`: provisions isolated workers and reaps expired workspaces.
- `sandbox-worker`: short-lived disposable container/node, no shared credentials.
- `postgres`: PostgreSQL 18.7 with pgvector 0.8.7, ParadeDB `pg_search` 0.27.1, configured `shared_preload_libraries`, and backups. Managed hosting must explicitly support this extension/version; otherwise deploy the compatible ParadeDB/PostgreSQL image or approve a separately evaluated BM25 service.
- `redis`: managed Redis; no authoritative data.
- `object-store`: encrypted artifacts with tenant-scoped object keys and retention.
- `kms`: encryption and signing keys.

### 7.2 Queueing and concurrency

Use a durable queue abstraction for graph starts, resumes, indexing jobs, and sandbox lifecycle events. Redis may be the broker for non-authoritative notifications only if a Postgres outbox is the source of truth. Each run has one active graph worker lease; use advisory lock or lease row keyed by `(tenant_id, run_id)` to prevent concurrent graph execution. Duplicate events are idempotently ignored.

### 7.3 Cache rules

Cache key format: `pp:v1:{tenant_uuid}:{repo_uuid}:{commit_sha}:{retrieval_version}:{query_hash}`. Cache payload includes tenant/repository/commit/version metadata and is revalidated before return. Cache TTL <= 15 minutes for query results and <= 5 minutes for authorization-adjacent metadata. Do not cache approvals, secrets, membership decisions beyond a 60-second revocation window, or graph checkpoints in Redis. On repository disconnect or access revocation, invalidate that tenant/repository namespace.

### 7.4 Observability

Propagate `trace_id`, `run_id`, `tenant_id` (opaque UUID; not name), `tool_call_id`, `thread_id` hash, provider request ID, and sandbox execution ID. Do not add raw code, issue text, tokens, credentials, or PII as span attributes. Langfuse trace names identify nodes and model versions; OpenTelemetry exports service/HTTP/DB/sandbox metrics. Audit logs remain separate from probabilistic LLM traces.

### 7.5 Failure handling

- PostgreSQL unavailable: reject new runs and approvals; do not continue Tier-3 writes.
- Redis unavailable: API may degrade to DB-backed queue/cache bypass; no loss of durable run state.
- Model provider unavailable: use configured fallback; if both unavailable, pause safely.
- GitHub unavailable: preserve approved action as pending/retryable and reconcile before repeating.
- Sandbox worker lost: mark current execution `worker_lost`, provision a fresh worker only within remaining grant and budget, and rerun from immutable base SHA with idempotent command IDs.
- Sentry unavailable: proceed without Sentry context only if issue has adequate independent evidence; otherwise mark blocked.

## 8. ADRs required before these changes

An ADR is mandatory to change any of: tenancy scheme/RLS, graph checkpoint schema or serializer, tool tier mapping, tool manifest signing, Tier-3 interrupt semantics, sandbox isolation profile, GitHub App scopes, retention/deletion, model provider/fallback, embedding dimensions/model, or evaluation golden-set scoring. These are Tier-0 protected decisions per `constitution.md`.


## 9. Version and protocol references

Version choices in this document were checked against upstream release information on 2026-12-01. Re-check availability and security advisories before creating deployment images; do not float dependency versions.

- Python 3.14.10 release list: https://www.python.org/downloads/source/
- FastAPI 0.165.0 release notes: https://fastapi.tiangolo.com/release-notes/
- LangGraph 1.2.24: https://pypi.org/project/langgraph/
- LangGraph PostgreSQL checkpointer 3.2.1: https://pypi.org/project/langgraph-checkpoint-postgres/
- Next.js 16.4.6 release: https://github.com/vercel/next.js/releases/tag/v16.4.6
- PostgreSQL 18.7 release notes: https://www.postgresql.org/docs/release/18.7/
- pgvector 0.8.7 release notes: https://github.com/pgvector/pgvector/blob/master/CHANGELOG.md
- ParadeDB `pg_search` 0.27.1 release and PostgreSQL 18 build: https://github.com/paradedb/paradedb/releases/tag/v0.27.1
- ParadeDB installation and `shared_preload_libraries` requirement: https://github.com/paradedb/paradedb/blob/main/pg_search/README.md
- ParadeDB index/query documentation: https://www.paradedb.com/docs/reference/indexing/create-index.md and https://www.paradedb.com/docs/reference/full-text/score.md
- ParadeDB `pg_search` upstream package metadata identifies AGPL-3.0: https://github.com/paradedb/paradedb/blob/main/META.json.in
- FastMCP 4.2.6: https://pypi.org/project/fastmcp/
- Langfuse Python SDK 5.2.0: https://github.com/langfuse/langfuse-python
- Node.js 26.13.0 LTS release schedule/status: https://nodejs.org/en/about/previous-releases
- MCP authorization security considerations: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations
- LangGraph checkpoint persistence: https://langchain-ai.github.io/langgraph/reference/checkpoints/
- LangGraph interrupt/resume semantics: https://langchain-ai.github.io/langgraph/concepts/breakpoints/
