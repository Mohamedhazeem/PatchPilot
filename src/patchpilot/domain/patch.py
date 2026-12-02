"""Structured patch parsing + scope/security validation. No shell."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

MAX_DIFF_BYTES = 500_000
MAX_FILES = 30
PROTECTED_PATHS = (
    ".specify/memory/constitution.md",
    "AGENTS.md",
    "docs/security.md",
    "docs/constitution.md",
)
LOCKFILE_RE = re.compile(
    r"(^|/)(poetry\.lock|uv\.lock|package-lock\.json|pnpm-lock\.yaml|yarn\.lock)$"
)
VENDOR_RE = re.compile(r"(^|/)(vendor|node_modules|\.venv|dist|build)/")
BINARY_RE = re.compile(r"^diff --git .*?\n(?!.*\n?diff --git).*?GIT binary patch", re.M)


@dataclass(frozen=True)
class ParsedPatch:
    changed_paths: tuple[str, ...]
    diff_hash: str
    additions: int
    deletions: int


class PatchRejected(Exception):
    pass


def parse_and_validate(
    diff: str, *, base_commit_sha: str, expected_base_sha: str, allowed_paths: tuple[str, ...]
) -> ParsedPatch:
    if base_commit_sha != expected_base_sha:
        raise PatchRejected("base SHA mismatch")
    if len(diff.encode("utf-8")) > MAX_DIFF_BYTES:
        raise PatchRejected("diff too large")
    if BINARY_RE.search(diff):
        raise PatchRejected("binary patch not allowed")

    paths: list[str] = []
    additions = deletions = 0
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            paths.append(line[6:])
        elif line.startswith("+") and not line.startswith("+++"):
            additions += 1
        elif line.startswith("-") and not line.startswith("---"):
            deletions += 1

    if not paths:
        raise PatchRejected("no changed paths")
    if len(paths) > MAX_FILES:
        raise PatchRejected("too many files")

    for p in paths:
        if p in PROTECTED_PATHS:
            raise PatchRejected(f"protected path: {p}")
        if LOCKFILE_RE.search(p) or VENDOR_RE.search(p):
            raise PatchRejected(f"lockfile/vendored path: {p}")
        if not any(p == a or p.startswith(a) for a in allowed_paths):
            raise PatchRejected(f"out of scope: {p}")

    return ParsedPatch(
        tuple(paths), hashlib.sha256(diff.encode()).hexdigest(), additions, deletions
    )
