"""Approval payloads: canonical hash, single-use, base/diff binding."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import Enum
from uuid import UUID


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"
    EXPIRED = "expired"
    INVALIDATED = "invalidated"


@dataclass(frozen=True)
class PublishPayload:
    repository_id: UUID
    base_branch: str
    expected_base_sha: str
    branch_name: str
    diff_hash: str


def canonical_hash(payload: object) -> str:
    data = json.dumps(payload.__dict__, sort_keys=True, default=str)
    return hashlib.sha256(data.encode()).hexdigest()


class ApprovalInvalidated(Exception):
    pass


def revalidate(
    status: ApprovalStatus,
    *,
    stored_payload_hash: str,
    current_payload_hash: str,
    stored_manifest_hash: str,
    current_manifest_hash: str,
    stored_base_sha: str,
    current_base_sha: str,
    now: str,
    expires_at: str,
) -> None:
    if status is not ApprovalStatus.PENDING:
        raise ApprovalInvalidated(f"status is {status.value}")
    if now >= expires_at:
        raise ApprovalInvalidated("expired")
    if stored_payload_hash != current_payload_hash:
        raise ApprovalInvalidated("payload changed")
    if stored_manifest_hash != current_manifest_hash:
        raise ApprovalInvalidated("manifest changed")
    if stored_base_sha != current_base_sha:
        raise ApprovalInvalidated("base SHA changed")
