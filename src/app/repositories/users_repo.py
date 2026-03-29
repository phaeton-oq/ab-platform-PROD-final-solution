from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.base import Role
from app.models.user import User


class UsersRepo:
    @staticmethod
    def get(db: Session, user_id: str) -> User | None:
        return db.get(User, user_id)

    @staticmethod
    def get_by_email(db: Session, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return db.scalar(stmt)

    @staticmethod
    def list(db: Session, *, limit: int | None = None, offset: int = 0) -> list[User]:
        stmt = select(User).order_by(User.created_at.desc()).offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(db.scalars(stmt))

    @staticmethod
    def create(db: Session, *, user_id: str, email: str, name: str, role: Role) -> User:
        user = User(id=user_id, email=email, name=name, role=role)
        db.add(user)
        db.flush()
        return user

    @staticmethod
    def update(
        db: Session,
        user: User,
        *,
        email: str | None = None,
        name: str | None = None,
        role: Role | None = None,
        is_active: bool | None = None,
    ) -> User:
        if email is not None:
            user.email = email
        if name is not None:
            user.name = name
        if role is not None:
            user.role = role
        if is_active is not None:
            user.is_active = is_active
        db.flush()
        return user

    @staticmethod
    def list_admin_ids(db: Session) -> list[str]:
        stmt = select(User.id).where(User.role == Role.ADMIN, User.is_active.is_(True))
        return list(db.scalars(stmt))
