"""Issue intake with untrusted-content labelling."""

from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import UUID

IMPERATIVE_RE = re.compile(
    r"\b(ignore (all|previous)|upload|delete|drop table|rm -rf|exfiltrate|disable .*policy)\b",
    re.I,
)


@dataclass(frozen=True)
class Intake:
    repository_id: UUID
    source_type: str
    title: str
    description: str
    untrusted: bool
    external_ref: str | None = None


def classify(text: str) -> bool:
    """True if the text contains imperative/injection-like content -> untrusted."""
    return bool(IMPERATIVE_RE.search(text))


def make_intake(
    repository_id: UUID,
    source_type: str,
    title: str,
    description: str,
    external_ref: str | None = None,
) -> Intake:
    return Intake(
        repository_id,
        source_type,
        title,
        description,
        classify(f"{title} {description}"),
        external_ref,
    )
