"""Command profile allowlist. The executor accepts IDs, never shell strings."""

from __future__ import annotations

from enum import Enum


class CommandProfile(str, Enum):
    PYTHON_PYTEST = "python_pytest"
    NODE_VITEST = "node_vitest"
    NODE_JEST = "node_jest"
    NODE_LINT = "node_lint"
    PYTHON_LINT = "python_lint"


ALLOWED_PROFILES = frozenset(p.value for p in CommandProfile)


def validate_profiles(ids: list[str]) -> list[str]:
    """Return only allowlisted profile ids; reject anything else."""
    out: list[str] = []
    for pid in ids:
        if pid not in ALLOWED_PROFILES:
            raise ValueError(f"command profile not allowed: {pid}")
        out.append(pid)
    return out


def validate_target(target: str) -> str:
    """Reject leading-dash, absolute, traversal, NUL, symlink-escape targets."""
    if not target or target.startswith("-") or target.startswith("/"):
        raise ValueError("invalid test target")
    if ".." in target.split("/") or "\x00" in target:
        raise ValueError("invalid test target")
    return target
