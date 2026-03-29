from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    Base,
    ExperimentOutcome,
    ExperimentStatus,
    TimestampMixin,
    generate_uuid,
    utcnow,
)


class Experiment(Base, TimestampMixin):
    __tablename__ = "experiments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    flag_id: Mapped[str] = mapped_column(ForeignKey("feature_flags.id"), index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[ExperimentStatus] = mapped_column(
        Enum(ExperimentStatus),
        default=ExperimentStatus.DRAFT,
        index=True,
    )
    traffic_allocation_pct: Mapped[int] = mapped_column(Integer, nullable=False)
    targeting_rule_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    variants_json: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    metric_keys_json: Mapped[list[str]] = mapped_column(JSON, default=list)

    outcome: Mapped[ExperimentOutcome | None] = mapped_column(
        Enum(ExperimentOutcome),
        nullable=True,
    )
    outcome_comment: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    current_version: Mapped[int] = mapped_column(Integer, default=1)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


ALLOWED_TRANSITIONS: dict[ExperimentStatus, set[ExperimentStatus]] = {
    ExperimentStatus.DRAFT: {ExperimentStatus.IN_REVIEW},
    ExperimentStatus.IN_REVIEW: {
        ExperimentStatus.APPROVED,
        ExperimentStatus.DRAFT,
        ExperimentStatus.REJECTED,
    },
    ExperimentStatus.REJECTED: {ExperimentStatus.DRAFT},
    ExperimentStatus.APPROVED: {ExperimentStatus.RUNNING},
    ExperimentStatus.RUNNING: {ExperimentStatus.PAUSED, ExperimentStatus.COMPLETED},
    ExperimentStatus.PAUSED: {ExperimentStatus.RUNNING, ExperimentStatus.COMPLETED},
    ExperimentStatus.COMPLETED: {ExperimentStatus.ARCHIVED},
    ExperimentStatus.ARCHIVED: set(),
}


def mark_started(experiment: Experiment) -> None:
    experiment.started_at = utcnow()


def mark_completed(experiment: Experiment) -> None:
    experiment.completed_at = utcnow()
