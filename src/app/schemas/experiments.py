from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.base import ExperimentOutcome, ExperimentStatus, ReviewDecision


class VariantConfig(BaseModel):
    key: str
    value: str | int | float | bool
    weight_pct: int = Field(ge=0, le=100)
    is_control: bool = False


class ExperimentCreate(BaseModel):
    flag_key: str
    name: str
    traffic_allocation_pct: int = Field(ge=1, le=100)
    variants: list[VariantConfig]
    targeting_rule_json: dict | None = None
    metric_keys: list[str] = Field(default_factory=list)


class ExperimentUpdate(BaseModel):
    name: str | None = None
    traffic_allocation_pct: int | None = Field(default=None, ge=1, le=100)
    variants: list[VariantConfig] | None = None
    targeting_rule_json: dict | None = None
    metric_keys: list[str] | None = None


class ExperimentReviewRequest(BaseModel):
    decision: ReviewDecision
    comment: str = ""


class ExperimentCompleteRequest(BaseModel):
    outcome: ExperimentOutcome
    comment: str


class ExperimentResponse(BaseModel):
    id: str
    flag_id: str
    owner_id: str
    name: str
    status: ExperimentStatus
    traffic_allocation_pct: int
    targeting_rule_json: dict | None
    variants_json: list[dict]
    metric_keys_json: list[str]
    outcome: ExperimentOutcome | None = None
    outcome_comment: str | None = None


class ExperimentListResponse(BaseModel):
    items: list[ExperimentResponse]
