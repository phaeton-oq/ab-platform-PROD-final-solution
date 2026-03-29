from __future__ import annotations

from pydantic import BaseModel

from app.models.base import Role


class WhoAmIResponse(BaseModel):
    user_id: str
    role: Role
    name: str
    email: str
