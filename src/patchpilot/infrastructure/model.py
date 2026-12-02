"""Model gateway: real provider calls with primary + fallback (never on policy refusal)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from uuid import uuid4

import httpx


@dataclass
class ModelUsage:
    provider: str
    model_id: str
    input_tokens: int = 0
    output_tokens: int = 0
    amount_usd: float = 0.0
    provider_request_id: str = field(default_factory=lambda: uuid4().hex)


class ModelGateway:
    def __init__(self, primary: str, fallback: str, *, openai_key: str, anthropic_key: str):
        self.primary = primary
        self.fallback = fallback
        self._openai_key = openai_key
        self._anthropic_key = anthropic_key
        self._usages: list[ModelUsage] = []

    async def complete(self, prompt: str) -> tuple[str, ModelUsage]:
        if self._openai_key:
            try:
                return await self._call_openai(prompt)
            except (httpx.TimeoutException, json.JSONDecodeError):
                if self._anthropic_key:
                    return await self._call_anthropic(prompt)
                raise
        if self._anthropic_key:
            return await self._call_anthropic(prompt)
        raise RuntimeError("no model provider configured (set OPENAI_API_KEY)")

    async def _call_openai(self, prompt: str):
        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post(
                "https://api.openai.com/v1/responses",
                headers={"Authorization": f"Bearer {self._openai_key}"},
                json={"model": self.primary, "input": prompt},
            )
            r.raise_for_status()
            data = r.json()
        usage = ModelUsage(
            "openai", self.primary, data.get("input_tokens", 0), data.get("output_tokens", 0)
        )
        self._usages.append(usage)
        return data["output_text"], usage

    async def _call_anthropic(self, prompt: str):
        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": self._anthropic_key, "anthropic-version": "2023-06-01"},
                json={
                    "model": self.fallback,
                    "max_tokens": 1024,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            r.raise_for_status()
            data = r.json()
        usage = ModelUsage("anthropic", self.fallback)
        self._usages.append(usage)
        return data["content"][0]["text"], usage

    def total_cost_usd(self) -> float:
        return round(sum(u.amount_usd for u in self._usages), 4)
