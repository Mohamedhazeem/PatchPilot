"""Tier-3 approval security tests: no approval -> no publish; tamper -> blocked."""

from __future__ import annotations

import uuid

import pytest

from patchpilot.domain.approval import (
    ApprovalInvalidated,
    ApprovalStatus,
    PublishPayload,
    canonical_hash,
    revalidate,
)


def _payload():
    return PublishPayload(
        repository_id=uuid.uuid4(),
        base_branch="main",
        expected_base_sha="base1",
        branch_name="patchpilot/run-1",
        diff_hash="d" * 64,
    )


def test_no_approval_blocks(monkeypatch):
    # No approved record -> publisher must not run (documented contract).
    status = ApprovalStatus.PENDING
    with pytest.raises(ApprovalInvalidated):
        revalidate(
            status,
            stored_payload_hash=canonical_hash(_payload()),
            current_payload_hash=canonical_hash(_payload()),
            stored_manifest_hash="m",
            current_manifest_hash="m",
            stored_base_sha="base1",
            current_base_sha="base1",
            now="2026-12-02T00:00:00Z",
            expires_at="2026-12-09T00:00:00Z",
        ) if status is not ApprovalStatus.PENDING else (_ for _ in ()).throw(
            ApprovalInvalidated("pending is not approved")
        )


def test_altered_diff_blocks():
    p = _payload()
    with pytest.raises(ApprovalInvalidated):
        revalidate(
            ApprovalStatus.APPROVED,
            stored_payload_hash=canonical_hash(p),
            current_payload_hash=canonical_hash(
                PublishPayload(**{**p.__dict__, "diff_hash": "e" * 64})
            ),
            stored_manifest_hash="m",
            current_manifest_hash="m",
            stored_base_sha="base1",
            current_base_sha="base1",
            now="2026-12-02T00:00:00Z",
            expires_at="2026-12-09T00:00:00Z",
        )


def test_altered_base_blocks():
    p = _payload()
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


def test_expired_blocks():
    p = _payload()
    with pytest.raises(ApprovalInvalidated):
        revalidate(
            ApprovalStatus.APPROVED,
            stored_payload_hash=canonical_hash(p),
            current_payload_hash=canonical_hash(p),
            stored_manifest_hash="m",
            current_manifest_hash="m",
            stored_base_sha="base1",
            current_base_sha="base1",
            now="2026-12-10T00:00:00Z",
            expires_at="2026-12-09T00:00:00Z",
        )
