"""Per-run branch allocation. Distinct, namespaced branches."""

from __future__ import annotations

from uuid import UUID

BRANCH_PREFIX = "patchpilot"


def branch_for(run_id: UUID) -> str:
    return f"{BRANCH_PREFIX}/run-{run_id.hex[:12]}"
