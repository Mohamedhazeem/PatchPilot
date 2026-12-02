"""MCP signed tool manifest. Only allowlisted, non-dangerous tools are exposed."""

from __future__ import annotations

import hashlib
import hmac

ALLOWED_TOOLS = {
    "search_repository": 1,
    "read_file": 1,
    "get_commit_history": 1,
    "get_sentry_trace": 1,
    "find_related_issues": 1,
    "provision_sandbox": 2,
    "create_patch": 2,
    "run_test_suite": 2,
    "inspect_diff": 1,
    "create_pull_request": 3,
}
FORBIDDEN = {
    "shell",
    "exec",
    "write_file",
    "merge_pull_request",
    "approve_pull_request",
    "deploy",
}


def manifest_hash(secret: str) -> str:
    return hmac.new(
        secret.encode(), "|".join(sorted(ALLOWED_TOOLS)).encode(), hashlib.sha256
    ).hexdigest()


def exposed_tools() -> dict[str, int]:
    return {t: tier for t, tier in ALLOWED_TOOLS.items() if t not in FORBIDDEN}
