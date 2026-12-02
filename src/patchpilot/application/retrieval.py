"""Hybrid retrieval: dense + BM25 -> RRF -> rerank. Pure ranking functions."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from patchpilot.domain.evidence import EvidenceRef

RRF_K = 60
MAX_RESULTS = 20
DEFAULT_TOP_K = 8


def reciprocal_rank_fusion(
    ranked_lists: list[list[str]], k: int = RRF_K
) -> list[tuple[str, float]]:
    """Fuse ranked id lists into a single ranked list by RRF score."""
    scores: dict[str, float] = {}
    for lst in ranked_lists:
        for rank, doc_id in enumerate(lst):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)


@dataclass
class RetrievalResult:
    hits: list[EvidenceRef]
    retrieval_version: str
    candidate_count: int
    lexical_mode: str  # "pg_search_bm25" | "postgres_fts"


class RetrievalService:
    """Tenant/repo/commit scoping is enforced by the adapter + RLS."""

    def __init__(self, dense_search, bm25_search, reranker, tenant_id: UUID):
        self._dense = dense_search
        self._bm25 = bm25_search
        self._reranker = reranker
        self._tenant_id = tenant_id

    async def search(
        self, repository_id: UUID, commit_sha: str, query: str, top_k: int = DEFAULT_TOP_K
    ) -> RetrievalResult:
        top_k = max(1, min(top_k, MAX_RESULTS))
        dense = await self._dense(self._tenant_id, repository_id, commit_sha, query, 30)
        lexical_mode = "pg_search_bm25"
        try:
            bm25 = await self._bm25(self._tenant_id, repository_id, commit_sha, query, 30)
        except NotImplementedError:
            bm25 = []
            lexical_mode = "postgres_fts"  # labelled degraded fallback
        fused = reciprocal_rank_fusion([dense, bm25])[:30]
        reranked = await self._reranker(query, [d for d, _ in fused])
        return RetrievalResult(
            hits=reranked[:top_k],
            retrieval_version="v1",
            candidate_count=len(dense) + len(bm25),
            lexical_mode=lexical_mode,
        )
