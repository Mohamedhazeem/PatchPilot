"""Planner node: typed plan validated against server-registered capabilities."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PlanStep:
    tool: str
    args: dict
    tier: int


class CapabilityRegistry:
    """Server-owned. The model cannot add tools or raise tiers."""

    def __init__(self, tools: dict[str, int]):
        self._tiers = dict(tools)

    def __contains__(self, tool: str) -> bool:
        return tool in self._tiers

    def validate(self, steps: list[PlanStep]) -> list[PlanStep]:
        for s in steps:
            if s.tool not in self._tiers:
                raise ValueError(f"unknown tool: {s.tool}")
            if self._tiers[s.tool] != s.tier:
                raise ValueError(f"tier mismatch for {s.tool}")
            if s.tier > 2:
                raise ValueError(f"unbounded action requires approval: {s.tool}")
        return steps
