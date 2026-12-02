"""Path safety: reject traversal and symlink escape."""

from __future__ import annotations

import os
from pathlib import Path


class UnsafePath(Exception):
    pass


def safe_join(root: str, rel: str) -> str:
    if "\x00" in rel or rel.startswith("/") or ".." in Path(rel).parts:
        raise UnsafePath("invalid relative path")
    base = Path(root).resolve()
    target = (base / rel).resolve()
    if os.path.commonpath([str(base), str(target)]) != str(base):
        raise UnsafePath("path escapes root")
    if target.is_symlink():
        raise UnsafePath("symlink not allowed")
    return str(target)
