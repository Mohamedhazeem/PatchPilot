"""Repository ingestion + index size limits (configurable, default 10 GB / 50 MB)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import text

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


def _chunk(text: str, size: int = 1200) -> list[str]:
    return [text[i : i + size] for i in range(0, len(text), size)] or [""]


async def index_repository(session, embed, *, tenant_id, repository_id, commit_sha, root,
                           limits: IndexLimits) -> dict:
    """Walk the snapshot, chunk code, embed, and insert tenant/repo/commit-scoped rows."""
    indexed = skipped = 0
    for path in Path(root).rglob("*"):
        if not path.is_file():
            continue
        size = path.stat().st_size
        status = file_status(size, limits)
        if status == SKIP:
            skipped += 1
            continue
        content = path.read_text(errors="ignore")
        content_hash = hashlib.sha256(content.encode()).hexdigest()
        rel = str(path.relative_to(root))
        doc = await session.execute(
            text(
                "INSERT INTO app.repository_documents "
                "(tenant_id, repository_id, source_type, commit_sha, source_key, path, "
                " content_hash, byte_size, indexing_status) "
                "VALUES (:t, :r, 'code', :c, :k, :p, :h, :b, 'indexed') RETURNING id::text"
            ),
            {"t": str(tenant_id), "r": str(repository_id), "c": commit_sha,
             "k": rel, "p": rel, "h": content_hash, "b": size},
        )
        doc_id = (await doc.first())[0]
        for i, chunk in enumerate(_chunk(content)):
            emb = await embed(chunk)
            await session.execute(
                text(
                    "INSERT INTO app.retrieval_chunks "
                    "(tenant_id, repository_id, document_id, commit_sha, chunk_index, "
                    " content, embedding, embedding_model, embedding_revision) "
                    "VALUES (:t, :r, :d, :c, :i, :content, :emb, :m, :rev)"
                ),
                {"t": str(tenant_id), "r": str(repository_id), "d": doc_id, "c": commit_sha,
                 "i": i, "content": chunk, "emb": emb, "m": "text-embedding-3-small",
                 "rev": "2026-01-01"},
            )
        indexed += 1
    return {"indexed": indexed, "skipped": skipped}