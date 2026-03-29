from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.base import LearningAction, LearningOutcome


class LearningCreate(BaseModel):
    experiment_id: str
    title: str
    hypothesis: str
    primary_metric_key: str
    guardrail_keys: list[str] = Field(default_factory=list)
    outcome: LearningOutcome
    action: LearningAction
    summary: str
    tags: list[str] = Field(default_factory=list)
    context_json: dict = Field(default_factory=dict)
    report_url: str | None = None
    ticket_url: str | None = None


class LearningUpdate(BaseModel):
    title: str | None = None
    hypothesis: str | None = None
    primary_metric_key: str | None = None
    guardrail_keys: list[str] | None = None
    outcome: LearningOutcome | None = None
    action: LearningAction | None = None
    summary: str | None = None
    tags: list[str] | None = None
    context_json: dict | None = None
    report_url: str | None = None
    ticket_url: str | None = None


class LearningResponse(BaseModel):
    id: str
    experiment_id: str
    flag_key: str
    owner_id: str
    title: str
    hypothesis: str
    primary_metric_key: str
    guardrail_keys_json: list[str]
    outcome: LearningOutcome
    action: LearningAction
    summary: str
    tags_json: list[str]
    context_json: dict
    report_url: str | None
    ticket_url: str | None
    created_at: datetime
    updated_at: datetime


class LearningListResponse(BaseModel):
    items: list[LearningResponse]


class LearningRevisionResponse(BaseModel):
    id: int
    learning_id: str
    revision: int
    editor_id: str | None
    snapshot_json: dict
    created_at: datetime


class SimilarLearningResponse(BaseModel):
    learning_id: str
    experiment_id: str
    title: str
    outcome: LearningOutcome
    score: int
    summary: str


class SimilarLearningListResponse(BaseModel):
    items: list[SimilarLearningResponse]
