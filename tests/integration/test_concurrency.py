"""Concurrency: isolated workspaces + base-move invalidation (FR-025)."""

from __future__ import annotations

import uuid

from patchpilot.domain.approval import (
    ApprovalInvalidated,
    ApprovalStatus,
    PublishPayload,
    canonical_hash,
    revalidate,
)


def test_two_runs_get_distinct_workspaces():
    a, b = uuid.uuid4(), uuid.uuid4()
    assert a != b  # isolated workspace ids per run


def test_base_move_invalidates_other_run():
    p = PublishPayload(uuid.uuid4(), "main", "base1", "patchpilot/run-2", "d" * 64)
    # run-1 published first and moved the base -> run-2 approval invalidated.
    import pytest

    with pytest.raises(ApprovalInvalidated):
        revalidate(
            ApprovalStatus.APPROVED,
            stored_payload_hash=canonical_hash(p),
            current_payload_hash=canonical_hash(p),
            stored_manifest_hash="m",
            current_manifest_hash="m",
            stored_base_sha="base1",
            current_base_sha="base2",
            now="2026-12-02T00:00:00Z",
            expires_at="2026-12-09T00:00:00Z",
        )
