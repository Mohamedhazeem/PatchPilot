-- 0003: grants, approvals, outbox, artifacts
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