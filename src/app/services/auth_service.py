from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import UnauthorizedError, ValidationFailure
from app.models.base import Role
from app.repositories.users_repo import UsersRepo


class AuthService:
    @staticmethod
    def resolve_actor(db: Session, *, user_id: str, role_raw: str):
        if not user_id:
            raise UnauthorizedError("missing X-User-Id")
        if not role_raw:
            raise UnauthorizedError("missing X-Role")

        try:
            role = Role(role_raw.lower())
        except Exception as exc:
            raise ValidationFailure("invalid role", details={"role": role_raw}) from exc

        user = UsersRepo.get(db, user_id)
        if user is None:
            user = UsersRepo.create(
                db,
                user_id=user_id,
                email=f"{user_id}@local",
                name=user_id,
                role=role,
            )
        else:
            if user.role != role:
                UsersRepo.update(db, user, role=role)

        return user
