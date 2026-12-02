"""Run state machine: 15 explicit states, legal transitions only."""

from __future__ import annotations

from enum import Enum


class RunState(str, Enum):
    QUEUED = "queued"
    PLANNING = "planning"
    INVESTIGATING = "investigating"
    AWAITING_TIER2 = "awaiting_tier2_approval"
    REPRODUCING = "reproducing"
    PATCHING = "patching"
    VALIDATING = "validating"
    AWAITING_TIER3 = "awaiting_tier3_approval"
    PR_OPENED = "pr_opened"
    BLOCKED = "blocked"
    NOT_REPRODUCED = "not_reproduced"
    TESTS_FAILED = "tests_failed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    FAILED = "failed"


TERMINAL = {
    RunState.PR_OPENED,
    RunState.BLOCKED,
    RunState.NOT_REPRODUCED,
    RunState.TESTS_FAILED,
    RunState.REJECTED,
    RunState.CANCELLED,
    RunState.FAILED,
}

_ALLOWED: dict[RunState, set[RunState]] = {
    RunState.QUEUED: {RunState.PLANNING, RunState.CANCELLED, RunState.FAILED},
    RunState.PLANNING: {RunState.INVESTIGATING, RunState.BLOCKED, RunState.FAILED},
    RunState.INVESTIGATING: {RunState.AWAITING_TIER2, RunState.NOT_REPRODUCED, RunState.BLOCKED},
    RunState.AWAITING_TIER2: {RunState.REPRODUCING, RunState.REJECTED, RunState.CANCELLED},
    RunState.REPRODUCING: {RunState.PATCHING, RunState.NOT_REPRODUCED, RunState.BLOCKED},
    RunState.PATCHING: {RunState.VALIDATING, RunState.BLOCKED, RunState.FAILED},
    RunState.VALIDATING: {RunState.AWAITING_TIER3, RunState.TESTS_FAILED, RunState.BLOCKED},
    RunState.AWAITING_TIER3: {RunState.PR_OPENED, RunState.REJECTED, RunState.CANCELLED},
    RunState.PR_OPENED: set(),
    RunState.BLOCKED: set(),
    RunState.NOT_REPRODUCED: set(),
    RunState.TESTS_FAILED: set(),
    RunState.REJECTED: set(),
    RunState.CANCELLED: set(),
    RunState.FAILED: set(),
}


class IllegalTransition(Exception):
    def __init__(self, src: RunState, dst: RunState):
        super().__init__(f"illegal transition {src.value} -> {dst.value}")
        self.src = src
        self.dst = dst


def can_transition(src: RunState, dst: RunState) -> bool:
    return dst in _ALLOWED.get(src, set())


def transition(src: RunState, dst: RunState, audit=None) -> RunState:
    if not can_transition(src, dst):
        if audit is not None:
            payload = dict(
                action="run.illegal_transition",
                entity_type="run",
                metadata_redacted={"src": src.value, "dst": dst.value},
            )
            if hasattr(audit, "next"):
                audit.next(**payload)
            else:
                audit(**payload)
        raise IllegalTransition(src, dst)
    return dst
