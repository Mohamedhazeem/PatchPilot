"""Model gateway skeleton. Records provider/model/tokens/cost/request id.

Primary gpt-6.2-sol; fallback claude-sonnet-5-5 ONLY for transient/format
failures, never to evade a policy refusal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4


@dataclass
class ModelUsage:
    provider: str
    model_id: str
    input_tokens: int = 0
    output_tokens: int = 0
    amount_usd: float = 0.0
    provider_request_id: str = field(default_factory=lambda: uuid4().hex)


class ModelGateway:
    def __init__(self, primary: str, fallback: str):
        self.primary = primary
        self.fallback = fallback
        self._usages: list[ModelUsage] = []

    def record(self, usage: ModelUsage) -> None:
        self._usages.append(usage)

    def total_cost_usd(self) -> float:
        return round(sum(u.amount_usd for u in self._usages), 4)

    def may_switch_to_fallback(self, error: Exception) -> bool:
        # Only transient/format errors; policy/authorization errors return False.
        name = type(error).__name__.lower()
        return "timeout" in name or "transient" in name or "format" in name