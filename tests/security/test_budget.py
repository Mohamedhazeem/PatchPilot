"""Budget hard-stop tests (FR-014, SC-008)."""

from __future__ import annotations

from patchpilot.application.budget import MAX_COST_USD, MAX_TOOL_CALLS, Budget


def test_tool_call_ceiling():
    b = Budget(tool_calls=MAX_TOOL_CALLS)
    assert b.exhausted()


def test_cost_ceiling_is_hard():
    b = Budget()
    b.charge(cost=MAX_COST_USD)
    assert b.exhausted()
    assert b.cost_usd == MAX_COST_USD  # never silently raised


def test_not_exhausted_initially():
    assert not Budget().exhausted()
