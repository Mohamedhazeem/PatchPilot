"""Model-output validation: schema parse + domain invariants before effect."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, ValidationError


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ToolCall(StrictModel):
    tool: str
    tier: int
    args: dict


def parse_model_output(raw: dict) -> ToolCall:
    """Raises ValidationError on schema violation; callers must treat as failure."""
    return ToolCall.model_validate(raw)


def is_valid(raw: dict) -> bool:
    try:
        parse_model_output(raw)
        return True
    except ValidationError:
        return False