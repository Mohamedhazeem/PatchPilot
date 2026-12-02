"""Approval notification dispatcher: in-app + email + signed webhook.

Best-effort, idempotent by an approval-scoped key; never blocks the decision.
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class ApprovalNotice:
    approval_id: UUID
    run_id: UUID
    tenant_id: UUID
    summary: str


def idempotency_key(notice: ApprovalNotice) -> str:
    return hashlib.sha256(f"{notice.tenant_id}:{notice.approval_id}".encode()).hexdigest()


class NotificationDispatcher:
    def __init__(self, emailer, webhook, secret: str):
        self._emailer = emailer
        self._webhook = webhook
        self._secret = secret.encode()

    async def dispatch(self, notice: ApprovalNotice) -> dict:
        key = idempotency_key(notice)
        results = {}
        for channel, fn in (("email", self._emailer), ("webhook", self._webhook)):
            try:
                results[channel] = await fn(notice, key)
            except Exception:
                results[channel] = "failed"  # best-effort; decision unaffected
        return results

    def sign(self, body: bytes) -> str:
        return hmac.new(self._secret, body, hashlib.sha256).hexdigest()
