"""Run state machine unit tests."""

from __future__ import annotations

import pytest

from patchpilot.domain.run import (
    IllegalTransition,
    RunState,
    can_transition,
    transition,
)


def test_legal_transition():
    assert can_transition(RunState.QUEUED, RunState.PLANNING)
    assert transition(RunState.QUEUED, RunState.PLANNING) is RunState.PLANNING


def test_illegal_transition_raises():
    with pytest.raises(IllegalTransition):
        transition(RunState.QUEUED, RunState.PR_OPENED)


def test_terminal_states_have_no_exits():
    for state in (RunState.PR_OPENED, RunState.BLOCKED, RunState.CANCELLED):
        assert not can_transition(state, RunState.PLANNING)


def test_illegal_transition_is_audited():
    calls = []

    class Audit:
        def next(self, **kw):
            calls.append(kw)

    with pytest.raises(IllegalTransition):
        transition(RunState.QUEUED, RunState.PR_OPENED, audit=Audit())
    assert calls and calls[0]["action"] == "run.illegal_transition"


def test_fifteen_states():
    assert len(list(RunState)) == 15
