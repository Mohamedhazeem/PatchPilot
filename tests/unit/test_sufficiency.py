"""Evidence sufficiency tests (US3/AC2)."""

from __future__ import annotations

from patchpilot.application.sufficiency import evaluate


def test_no_evidence_is_unverified():
    s = evaluate(0, has_gold=False)
    assert not s.enough and s.action == "unverified"


def test_sufficient():
    s = evaluate(3, has_gold=True)
    assert s.enough and s.action == "proceed"


def test_request_more():
    s = evaluate(1, has_gold=False)
    assert s.action == "request_more"
