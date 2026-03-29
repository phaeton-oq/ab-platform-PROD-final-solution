from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    AutopilotDecisionType,
    AutopilotMode,
    AutopilotSafetyAction,
    Base,
    TimestampMixin,
    generate_uuid,
    utcnow,
)


class AutopilotPlan(Base, TimestampMixin):
    __tablename__ = "autopilot_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id"), unique=True, index=True, nullable=False
    )
    mode: Mapped[AutopilotMode] = mapped_column(Enum(AutopilotMode), default=AutopilotMode.MANUAL)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    steps_json: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)
    current_step_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    min_step_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    min_exposures_total: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    min_exposures_per_variant: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    max_error_rate: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)
    max_latency_avg: Mapped[float] = mapped_column(Float, default=1000.0, nullable=False)
    safety_action: Mapped[AutopilotSafetyAction] = mapped_column(
        Enum(AutopilotSafetyAction), default=AutopilotSafetyAction.PAUSE
    )
    last_evaluated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_transition_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class AutopilotDecisionLog(Base):
    __tablename__ = "autopilot_decision_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[str] = mapped_column(
        ForeignKey("autopilot_plans.id"), index=True, nullable=False
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id"), index=True, nullable=False
    )
    decision_type: Mapped[AutopilotDecisionType] = mapped_column(
        Enum(AutopilotDecisionType), nullable=False
    )
    from_step: Mapped[int | None] = mapped_column(Integer, nullable=True)
    to_step: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    metrics_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
