"""Embedding + lexical search adapters. Tenant/repo/commit scoped, parameterized."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import text

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_REVISION = "2026-01-01"
DIMENSIONS = 1536


async def dense_search(
    session, tenant_id: UUID, repository_id: UUID, commit_sha: str, embedding: list[float], top: int
) -> list[str]:
    sql = text(
        "SELECT id::text FROM app.retrieval_chunks "
        "WHERE tenant_id = :tenant_id AND repository_id = :repository_id "
        "AND commit_sha = :commit_sha "
        "ORDER BY embedding <=> :embedding LIMIT :top"
    )
    rows = await session.execute(
        sql,
        {
            "tenant_id": str(tenant_id),
            "repository_id": str(repository_id),
            "commit_sha": commit_sha,
            "embedding": embedding,
            "top": top,
        },
    )
    return [r[0] for r in rows]


async def bm25_search(
    session, tenant_id: UUID, repository_id: UUID, commit_sha: str, query: str, top: int
) -> list[str]:
    sql = text(
        "SELECT id::text FROM app.retrieval_chunks "
        "WHERE tenant_id = :tenant_id AND repository_id = :repository_id "
        "AND commit_sha = :commit_sha "
        "ORDER BY search_vector @@ plainto_tsquery('english', :query) DESC LIMIT :top"
    )
    rows = await session.execute(
        sql,
        {
            "tenant_id": str(tenant_id),
            "repository_id": str(repository_id),
            "commit_sha": commit_sha,
            "query": query,
            "top": top,
        },
    )
    return [r[0] for r in rows]


async def rerank(query: str, ids: list[str]) -> list:
    raise NotImplementedError("cross-encoder reranker requires model wiring")
