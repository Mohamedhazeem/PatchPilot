"""Repository ingestion + index size limits (configurable, default 10 GB / 50 MB)."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_MAX_REPO_BYTES = 10 * 1024**3
DEFAULT_MAX_FILE_BYTES = 50 * 1024**2
SKIP = "skipped"
INDEXED = "indexed"


@dataclass
class IndexLimits:
    max_repo_bytes: int = DEFAULT_MAX_REPO_BYTES
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES


def file_status(size_bytes: int, limits: IndexLimits) -> str:
    return INDEXED if size_bytes <= limits.max_file_bytes else SKIP


async def index_repository(
    repo, *, tenant_id, repository_id, commit_sha, limits: IndexLimits
) -> dict:
    """Walk the snapshot, chunk code, embed, and insert tenant/repo/commit-scoped rows.

    Files above limits.max_file_bytes are recorded as `skipped`.
    """
    raise NotImplementedError("snapshot walk + embedding require provider wiring")
