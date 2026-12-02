"""Labelled FTS fallback guard (FR-009): fallback must be labelled, never BM25."""

from __future__ import annotations

import uuid

from patchpilot.application.retrieval import RetrievalService


async def test_fallback_is_labelled(monkeypatch):
    async def dense(*a, **k):
        return ["a", "b"]

    async def bm25(*a, **k):
        raise NotImplementedError("pg_search unavailable")

    async def rerank(q, ids):
        from patchpilot.domain.evidence import EvidenceRef

        return [EvidenceRef(i, uuid.uuid4(), "sha", "p", 1, 1, "h") for i in ids]

    svc = RetrievalService(dense, bm25, rerank, uuid.uuid4())
    res = await svc.search(uuid.uuid4(), "sha", "q")
    assert res.lexical_mode == "postgres_fts"  # labelled degraded path
    assert res.lexical_mode != "pg_search_bm25"


async def test_bm25_success_is_not_fallback():
    async def dense(*a, **k):
        return ["a"]

    async def bm25(*a, **k):
        return ["a"]

    async def rerank(q, ids):
        from patchpilot.domain.evidence import EvidenceRef

        return [EvidenceRef(i, uuid.uuid4(), "sha", "p", 1, 1, "h") for i in ids]

    svc = RetrievalService(dense, bm25, rerank, uuid.uuid4())
    res = await svc.search(uuid.uuid4(), "sha", "q")
    assert res.lexical_mode == "pg_search_bm25"
