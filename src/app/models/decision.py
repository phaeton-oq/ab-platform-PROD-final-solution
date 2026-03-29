from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, DecisionSource, generate_uuid, utcnow


class Decision(Base):
    __tablename__ = "decisions"
    __table_args__ = (
        Index("ix_decision_subject_experiment", "subject_id", "experiment_id"),
        Index("ix_decision_flag_subject", "flag_key", "subject_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    subject_id: Mapped[str] = mapped_column(String(128), index=True)
    flag_key: Mapped[str] = mapped_column(String(128), index=True)
    experiment_id: Mapped[str | None] = mapped_column(ForeignKey("experiments.id"), nullable=True)
    variant_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    value_json: Mapped[object] = mapped_column(JSON, nullable=True)
    source: Mapped[DecisionSource] = mapped_column(Enum(DecisionSource), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
