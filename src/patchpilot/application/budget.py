"""Per-run budget enforcement. Hard stop when any limit is reached."""

from __future__ import annotations

from dataclasses import dataclass

MAX_TOOL_CALLS = 30
MAX_WALL_SECONDS = 15 * 60
MAX_MODEL_CALLS = 20
MAX_COST_USD = 5.00


@dataclass
class Budget:
    tool_calls: int = 0
    wall_seconds: int = 0
    model_calls: int = 0
    cost_usd: float = 0.0

    def exhausted(self) -> bool:
        return (
            self.tool_calls >= MAX_TOOL_CALLS
            or self.wall_seconds >= MAX_WALL_SECONDS
            or self.model_calls >= MAX_MODEL_CALLS
            or self.cost_usd >= MAX_COST_USD
        )

    def charge(
        self, *, tool: bool = False, model: bool = False, wall: int = 0, cost: float = 0.0
    ) -> None:
        self.tool_calls += int(tool)
        self.model_calls += int(model)
        self.wall_seconds += wall
        self.cost_usd = round(self.cost_usd + cost, 4)
