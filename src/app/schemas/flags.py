from __future__ import annotations

from pydantic import BaseModel

from app.models.base import FlagValueType


class FlagCreate(BaseModel):
    key: str
    value_type: FlagValueType
    default_value: str | int | float | bool
    description: str | None = None


class FlagUpdateDefault(BaseModel):
    default_value: str | int | float | bool


class FlagResponse(BaseModel):
    key: str
    value_type: FlagValueType
    default_value: object
    description: str | None = None
