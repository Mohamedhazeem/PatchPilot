-- 0005: tool invocations, usage, audit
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

-- Append-only: block any UPDATE/DELETE on audit rows.
CREATE OR REPLACE FUNCTION app.deny_audit_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'audit_events is append-only';
END $$;

CREATE TRIGGER deny_audit_mutation
  BEFORE UPDATE OR DELETE ON app.audit_events
  FOR EACH ROW EXECUTE FUNCTION app.deny_audit_mutation();