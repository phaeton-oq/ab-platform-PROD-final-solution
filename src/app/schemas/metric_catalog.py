from __future__ import annotations

from pydantic import BaseModel


class MetricCreate(BaseModel):
    key: str
    name: str
    description: str = ""
    formula_json: dict
    requires_exposure: bool = True
    is_guardrail: bool = False


class MetricUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    formula_json: dict | None = None
    requires_exposure: bool | None = None
    is_guardrail: bool | None = None
    is_archived: bool | None = None


class MetricResponse(BaseModel):
    key: str
    name: str
    description: str
    formula_json: dict
    requires_exposure: bool
    is_guardrail: bool
    is_archived: bool
