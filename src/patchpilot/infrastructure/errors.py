"""Stable error envelope. Never leaks stack traces, SQL, secrets, or hostnames."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ErrorCode:
    code: str
    retryable: bool = False


REPOSITORY_NOT_AUTHORIZED = ErrorCode("repository_not_authorized")
TENANT_CONTEXT_REQUIRED = ErrorCode("tenant_context_required")
FORBIDDEN = ErrorCode("forbidden")
NOT_FOUND = ErrorCode("not_found")
RATE_LIMITED = ErrorCode("rate_limited", retryable=True)
INTERNAL = ErrorCode("internal")


def envelope(code: ErrorCode, message: str, request_id: str) -> dict:
    return {
        "error": {
            "code": code.code,
            "message": message,
            "request_id": request_id,
            "retryable": code.retryable,
        }
    }
