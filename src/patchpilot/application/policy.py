"""Server-side role policy. The model never grants authority."""

from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MAINTAINER = "maintainer"
    DEVELOPER = "developer"
    VIEWER = "viewer"


_RANK = {
    Role.VIEWER: 0,
    Role.DEVELOPER: 1,
    Role.MAINTAINER: 2,
    Role.ADMIN: 3,
    Role.OWNER: 4,
}

# action -> minimum role rank required
_ACTION_MIN_RANK = {
    "repo:read": 0,
    "issue:create": 1,
    "run:create": 1,
    "repo:connect": 2,
    "tier2:approve": 2,
    "tier3:approve": 3,
    "tenant:manage": 4,
}


def allowed(role: Role, action: str) -> bool:
    required = _ACTION_MIN_RANK.get(action)
    if required is None:
        return False
    return _RANK[role] >= required
