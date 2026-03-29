from __future__ import annotations

from pydantic import BaseModel, Field


class EventTypeCreate(BaseModel):
    key: str
    name: str
    description: str = ""
    required_props_json: list[str] = Field(default_factory=list)
    requires_exposure: bool = False


class EventTypeUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    required_props_json: list[str] | None = None
    requires_exposure: bool | None = None
    is_archived: bool | None = None


class EventTypeResponse(BaseModel):
    key: str
    name: str
    description: str
    required_props_json: list[str]
    requires_exposure: bool
    is_archived: bool
