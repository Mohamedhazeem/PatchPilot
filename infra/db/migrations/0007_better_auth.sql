-- 0007: better-auth schema (schema `auth`) + tenant membership resolver.
-- Re-runnable: every statement is idempotent (alembic env.py replays all files).
-- better-auth table DDL derived from the pinned better-auth release via
-- `npx @better-auth/cli generate` (tables: user, session, account, verification, jwks).

CREATE SCHEMA IF NOT EXISTS auth;

CREATE TABLE IF NOT EXISTS auth."user" (
    id text PRIMARY KEY,
    name text NOT NULL,
    email text NOT NULL UNIQUE,
    "emailVerified" boolean NOT NULL DEFAULT false,
    image text,
    "createdAt" timestamptz NOT NULL DEFAULT now(),
    "updatedAt" timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS auth.session (
    id text PRIMARY KEY,
    "expiresAt" timestamptz NOT NULL,
    token text NOT NULL UNIQUE,
    "createdAt" timestamptz NOT NULL DEFAULT now(),
    "updatedAt" timestamptz NOT NULL DEFAULT now(),
    "ipAddress" text,
    "userAgent" text,
    "userId" text NOT NULL REFERENCES auth."user"(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS session_user_id_idx ON auth.session ("userId");

CREATE TABLE IF NOT EXISTS auth.account (
    id text PRIMARY KEY,
    "accountId" text NOT NULL,
    "providerId" text NOT NULL,
    "userId" text NOT NULL REFERENCES auth."user"(id) ON DELETE CASCADE,
    "accessToken" text,
    "refreshToken" text,
    "idToken" text,
    "accessTokenExpiresAt" timestamptz,
    "refreshTokenExpiresAt" timestamptz,
    scope text,
    password text,
    "createdAt" timestamptz NOT NULL DEFAULT now(),
    "updatedAt" timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS account_user_id_idx ON auth.account ("userId");

CREATE TABLE IF NOT EXISTS auth.verification (
    id text PRIMARY KEY,
    identifier text NOT NULL,
    value text NOT NULL,
    "expiresAt" timestamptz NOT NULL,
    "createdAt" timestamptz NOT NULL DEFAULT now(),
    "updatedAt" timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS verification_identifier_idx ON auth.verification (identifier);

CREATE TABLE IF NOT EXISTS auth.jwks (
    id text PRIMARY KEY,
    "publicKey" text NOT NULL,
    "privateKey" text NOT NULL,
    "createdAt" timestamptz NOT NULL DEFAULT now(),
    "expiresAt" timestamptz,
    alg text,
    crv text
);

-- The web app reads/writes only the auth schema; it never touches tenant tables.
GRANT USAGE ON SCHEMA auth TO app_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA auth TO app_runtime;

-- Membership resolver: the ONLY path that reads tenant membership before a
-- tenant context exists. SECURITY DEFINER so the runtime role can resolve
-- (issuer, subject) -> tenant without RLS; owned by the migration role.
CREATE OR REPLACE FUNCTION app_private.resolve_membership(
    p_issuer text,
    p_subject text
)
RETURNS TABLE (tenant_id uuid, user_id uuid, role text, email text, display_name text)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = app_private, app, pg_temp
AS $$
    SELECT m.tenant_id, u.id AS user_id, m.role, u.email::text, u.display_name
    FROM app.app_users u
    JOIN app.tenant_memberships m ON m.user_id = u.id
    WHERE u.oidc_issuer = p_issuer
      AND u.oidc_subject = p_subject
      AND m.status = 'active'
$$;

REVOKE ALL ON FUNCTION app_private.resolve_membership(text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app_private.resolve_membership(text, text) TO app_runtime;
