from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.base import AutopilotDecisionType, AutopilotMode, AutopilotSafetyAction


class AutopilotPlanUpsertRequest(BaseModel):
    mode: AutopilotMode = AutopilotMode.MANUAL
    steps: list[int] = Field(default_factory=lambda: [1, 5, 10, 25, 50, 100])
    min_step_minutes: int = Field(default=30, ge=1, le=10_080)
    min_exposures_total: int = Field(default=100, ge=1, le=10_000_000)
    min_exposures_per_variant: int = Field(default=50, ge=1, le=10_000_000)
    max_error_rate: float = Field(default=0.1, ge=0, le=1)
    max_latency_avg: float = Field(default=1000.0, ge=0, le=1_000_000)
    safety_action: AutopilotSafetyAction = AutopilotSafetyAction.PAUSE


class AutopilotPlanResponse(BaseModel):
    id: str
    experiment_id: str
    mode: AutopilotMode
    is_enabled: bool
    steps_json: list[int]
    current_step_index: int
    min_step_minutes: int
    min_exposures_total: int
    min_exposures_per_variant: int
    max_error_rate: float
    max_latency_avg: float
    safety_action: AutopilotSafetyAction
    last_evaluated_at: datetime | None
    last_transition_at: datetime | None


class AutopilotOverrideStepRequest(BaseModel):
    target_step_index: int = Field(ge=0, le=100)
    reason: str = Field(min_length=1, max_length=500)


class AutopilotDecisionLogResponse(BaseModel):
    id: int
    plan_id: str
    experiment_id: str
    decision_type: AutopilotDecisionType
    from_step: int | None
    to_step: int | None
    reason: str
    metrics_json: dict
    created_by: str | None
    created_at: datetime


class AutopilotDecisionLogListResponse(BaseModel):
    items: list[AutopilotDecisionLogResponse]
