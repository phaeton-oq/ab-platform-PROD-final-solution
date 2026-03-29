from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.base import DecisionSource


class DecideRequest(BaseModel):
    subject_id: str
    attributes: dict = Field(default_factory=dict)
    flag_keys: list[str]


class DecideItem(BaseModel):
    flag_key: str
    value: object | None
    decision_id: str
    source: DecisionSource
    reason: str
    experiment_id: str | None = None
    variant_key: str | None = None


class DecideResponse(BaseModel):
    decisions: list[DecideItem]
