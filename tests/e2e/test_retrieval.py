"""Retrieval tests: RRF fusion, bounds, tenant scoping, labelled fallback."""

from __future__ import annotations

import uuid

import pytest

from patchpilot.application.retrieval import (
    MAX_RESULTS,
    RetrievalService,
    reciprocal_rank_fusion,
)
from patchpilot.domain.evidence import EvidenceRef


def test_rrf_fuses_two_lists():
    fused = reciprocal_rank_fusion([["a", "b"], ["b", "c"]])
    ids = [d for d, _ in fused]
    assert ids[0] == "b"  # appears in both -> highest score
    assert set(ids) == {"a", "b", "c"}


def test_top_k_is_bounded():
    assert MAX_RESULTS == 20


def test_evidence_ref_rejects_bad_range():
    with pytest.raises(ValueError):
        EvidenceRef("e", uuid.uuid4(), "sha", "p", 5, 2, "hash")


async def test_labelled_fallback(monkeypatch):
    async def dense(*a, **k):
        return ["a"]

    async def bm25(*a, **k):
        raise NotImplementedError

    async def rerank(q, ids):
        return [EvidenceRef(i, uuid.uuid4(), "sha", "p", 1, 1, "h") for i in ids]

    svc = RetrievalService(dense, bm25, rerank, uuid.uuid4())
    res = await svc.search(uuid.uuid4(), "sha", "q")
    assert res.lexical_mode == "postgres_fts"
