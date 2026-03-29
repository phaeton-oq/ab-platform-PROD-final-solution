from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader

from app.core.errors import ForbiddenError
from app.core.security import HEADER_ROLE, HEADER_USER_ID
from app.db.session import get_db
from app.models.base import Role
from app.services.auth_service import AuthService
from app.services.rbac_service import RBACService

user_id_header = APIKeyHeader(
    name=HEADER_USER_ID,
    auto_error=False,
    scheme_name=HEADER_USER_ID,
    description=(
        "Demo actor id sent in header. Example values: admin, exp_owner, approver_1, viewer_1."
    ),
)
role_header = APIKeyHeader(
    name=HEADER_ROLE,
    auto_error=False,
    scheme_name=HEADER_ROLE,
    description=(
        "Demo RBAC role sent in header. Allowed values: admin, experimenter, approver, viewer."
    ),
)


def get_db_dep():
    yield from get_db()


def get_current_actor(
    db=Depends(get_db_dep),
    x_user_id: str | None = Security(user_id_header),
    x_role: str | None = Security(role_header),
):
    if x_role:
        try:
            Role(x_role.lower())
        except Exception as exc:
            raise ForbiddenError("invalid role", details={"role": x_role}) from exc
    return AuthService.resolve_actor(db, user_id=x_user_id or "", role_raw=x_role or "")


def require_roles(*roles: Role) -> Callable:
    allowed = set(roles)

    def _dependency(actor=Depends(get_current_actor)):
        RBACService.require_any(actor.role, allowed)
        return actor

    return _dependency
