"""Evidence reference: source-referenced, content-hashed, tenant/repo scoped."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class EvidenceRef:
    evidence_id: str
    repository_id: UUID
    commit_sha: str
    path: str
    line_start: int
    line_end: int
    content_hash: str
    source_type: str = "code"

    def __post_init__(self) -> None:
        if self.line_start < 1 or self.line_end < self.line_start:
            raise ValueError("invalid line range")
        if not self.commit_sha or not self.content_hash:
            raise ValueError("commit_sha and content_hash required")
        if self.source_type not in {"code", "documentation", "issue", "commit", "sentry"}:
            raise ValueError("invalid source_type")
