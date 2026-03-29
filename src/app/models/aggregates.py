from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, GuardrailAction, TimestampMixin, generate_uuid


class GuardrailRule(Base, TimestampMixin):
    __tablename__ = "guardrail_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    experiment_id: Mapped[str] = mapped_column(ForeignKey("experiments.id"), index=True)
    metric_key: Mapped[str] = mapped_column(String(128), nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    window_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[GuardrailAction] = mapped_column(Enum(GuardrailAction), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Aggregate(Base, TimestampMixin):
    __tablename__ = "aggregates"
    __table_args__ = (
        UniqueConstraint(
            "experiment_id",
            "variant_key",
            "metric_key",
            "bucket_start",
            name="uq_aggregate_bucket",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey("experiments.id"), index=True)
    variant_key: Mapped[str] = mapped_column(String(64), index=True)
    metric_key: Mapped[str] = mapped_column(String(128), index=True)
    bucket_start: Mapped[str] = mapped_column(String(32), index=True)
    value: Mapped[float] = mapped_column(Float, default=0.0)
