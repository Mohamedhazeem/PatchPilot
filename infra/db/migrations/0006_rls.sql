-- 0006: RLS + FORCE RLS + runtime roles. Missing tenant context fails closed.
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'external_connections','repositories','issues','agent_runs','agent_threads',
    'task_grants','approvals','outbox_events','artifacts','repository_documents',
    'retrieval_chunks','tool_invocations','usage_events','audit_events',
    'tenant_memberships'
  ]
  LOOP
    EXECUTE format('ALTER TABLE app.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE app.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON app.%I', t);
    EXECUTE format($f$CREATE POLICY tenant_isolation ON app.%I
        USING (tenant_id = app.current_tenant_id())
        WITH CHECK (tenant_id = app.current_tenant_id())$f$, t);
  END LOOP;
END $$;

-- Runtime roles are NOBYPASSRLS and do not own tables; migrations use app_migrator.
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_runtime') THEN
    CREATE ROLE app_runtime NOLOGIN NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_migrator') THEN
    CREATE ROLE app_migrator NOLOGIN BYPASSRLS;
  END IF;
END $$;

GRANT USAGE ON SCHEMA app, graph_state TO app_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA app TO app_runtime;
-- audit_events is append-only: runtime may only INSERT+SELECT.
REVOKE UPDATE, DELETE ON app.audit_events FROM app_runtime;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA app TO app_runtime;
GRANT ALL ON SCHEMA app TO app_migrator;