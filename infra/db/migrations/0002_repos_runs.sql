-- 0002: connections, repositories, issues, runs, threads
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