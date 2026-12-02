-- 0004: repository documents + retrieval chunks (pgvector + pg_search)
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
    -- pg_search needs one scalar unique key; id stays the UUID PK and tenant_id is
    -- still mandatory in every application predicate and enforced by RLS.
    PRIMARY KEY (id),
    UNIQUE (tenant_id, id),
    FOREIGN KEY (tenant_id, repository_id) REFERENCES app.repositories(tenant_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (tenant_id, document_id) REFERENCES app.repository_documents(tenant_id, id) ON DELETE RESTRICT,
    UNIQUE (tenant_id, document_id, chunk_index),
    CHECK (line_start IS NULL OR line_start > 0),
    CHECK (line_end IS NULL OR line_end >= line_start)
);

CREATE INDEX idx_chunks_embedding ON app.retrieval_chunks
    USING hnsw (embedding vector_cosine_ops);
CREATE INDEX idx_chunks_search ON app.retrieval_chunks
    USING bm25 (id) WITH (key_field = 'id');
CREATE INDEX idx_chunks_tenant_repo_commit ON app.retrieval_chunks (tenant_id, repository_id, commit_sha);