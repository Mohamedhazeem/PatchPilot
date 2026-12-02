"""Evidence sufficiency: request more context or mark the cause unverified."""

from __future__ import annotations

from dataclasses import dataclass

MIN_EVIDENCE = 2


@dataclass(frozen=True)
class Sufficiency:
    enough: bool
    action: str  # proceed | request_more | unverified
    reason: str


def evaluate(hit_count: int, has_gold: bool) -> Sufficiency:
    if has_gold and hit_count >= MIN_EVIDENCE:
        return Sufficiency(True, "proceed", "sufficient evidence")
    if hit_count == 0:
        return Sufficiency(False, "unverified", "no evidence; do not invent a location")
    return Sufficiency(False, "request_more", "insufficient evidence")
