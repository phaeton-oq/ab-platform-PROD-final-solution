from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ErrorItem(BaseModel):
    index: int
    event_id: str
    error: str
    details: dict | None = None


class MessageResponse(BaseModel):
    message: str


class TimeWindow(BaseModel):
    from_dt: datetime = Field(alias="from")
    to_dt: datetime = Field(alias="to")
