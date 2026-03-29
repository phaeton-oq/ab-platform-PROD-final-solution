from __future__ import annotations

from app.core.errors import ForbiddenError
from app.models.base import Role


class RBACService:
    @staticmethod
    def require_any(role: Role, allowed: set[Role]) -> None:
        if role not in allowed:
            raise ForbiddenError(
                "insufficient role", details={"role": role, "allowed": sorted(allowed)}
            )
