from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.base import GuardrailAction


class GuardrailRuleCreate(BaseModel):
    metric_key: str
    threshold: float
    window_minutes: int = Field(ge=1)
    action: GuardrailAction


class GuardrailRuleUpdate(BaseModel):
    threshold: float | None = None
    window_minutes: int | None = Field(default=None, ge=1)
    action: GuardrailAction | None = None
    is_active: bool | None = None


class GuardrailRuleResponse(BaseModel):
    id: str
    experiment_id: str
    metric_key: str
    threshold: float
    window_minutes: int
    action: GuardrailAction
    is_active: bool


class GuardrailTriggerResponse(BaseModel):
    id: str
    experiment_id: str
    metric_key: str
    threshold: float
    window_minutes: int
    action: GuardrailAction
    actual_value: float
    triggered_at: datetime
