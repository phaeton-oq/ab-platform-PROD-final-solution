from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.models.base import ExperimentOutcome


class VariantMetrics(BaseModel):
    variant_key: str
    metrics: dict[str, float]


class ExperimentReportResponse(BaseModel):
    experiment_id: str
    from_dt: datetime
    to_dt: datetime
    granularity: str
    variants: list[VariantMetrics]
    outcome: ExperimentOutcome | None = None
    outcome_comment: str | None = None
