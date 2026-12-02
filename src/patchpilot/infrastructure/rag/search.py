"""Embedding + lexical search adapters (skeletons). Tenant-scoped."""

from __future__ import annotations

from uuid import UUID

from patchpilot.domain.evidence import EvidenceRef

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_REVISION = "2026-01-01"
DIMENSIONS = 1536


async def dense_search(
    tenant_id: UUID, repository_id: UUID, commit_sha: str, query: str, top: int
) -> list[str]:
    """pgvector HNSW search filtered by tenant/repo/commit. Returns evidence ids."""
    return []


async def bm25_search(
    tenant_id: UUID, repository_id: UUID, commit_sha: str, query: str, top: int
) -> list[str]:
    """ParadeDB pg_search BM25. Raises NotImplementedError to signal fallback."""
    raise NotImplementedError("pg_search not available")


async def rerank(query: str, ids: list[str]) -> list[EvidenceRef]:
    """Pinned cross-encoder rerank of fused candidates."""
    return []