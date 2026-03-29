from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ErrorItem


class EventIn(BaseModel):
    event_id: str
    decision_id: str
    event_key: str
    occurred_at: datetime
    props: dict = Field(default_factory=dict)


class EventBatchRequest(BaseModel):
    events: list[EventIn]


class EventBatchResponse(BaseModel):
    accepted: int
    duplicates: int
    rejected: int
    errors: list[ErrorItem] = Field(default_factory=list)
