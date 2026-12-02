"""Investigation report builder: one versioned report, classified claims."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID

CLAIM_CLASSES = {"observed", "reproduced", "validated", "hypothesis", "unverified"}
SCHEMA_VERSION = "1.0"


@dataclass(frozen=True)
class Claim:
    text: str
    classification: str
    evidence_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.classification not in CLAIM_CLASSES:
            raise ValueError("invalid claim classification")


@dataclass
class InvestigationReport:
    run_id: UUID
    issue_id: UUID
    repository_id: UUID
    base_commit_sha: str
    status: str
    summary: str
    claims: list[Claim] = field(default_factory=list)
    schema_version: str = SCHEMA_VERSION
    revision: int = 1
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def add_claim(self, text: str, classification: str, evidence_ids: tuple[str, ...]) -> None:
        self.claims.append(Claim(text, classification, evidence_ids))
        self.revision += 1