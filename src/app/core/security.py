from __future__ import annotations

from app.models.base import Role

HEADER_USER_ID = "X-User-Id"
HEADER_ROLE = "X-Role"


def parse_role(value: str) -> Role:
    return Role(value.lower())
