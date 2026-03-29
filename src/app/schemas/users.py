from __future__ import annotations

from pydantic import BaseModel

from app.models.base import Role


class UserCreate(BaseModel):
    id: str
    email: str
    name: str
    role: Role


class UserUpdate(BaseModel):
    email: str | None = None
    name: str | None = None
    role: Role | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: Role
    is_active: bool
