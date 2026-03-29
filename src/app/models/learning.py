from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    Base,
    LearningAction,
    LearningOutcome,
    TimestampMixin,
    generate_uuid,
    utcnow,
)


class Learning(Base, TimestampMixin):
    __tablename__ = "learnings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id"), unique=True, index=True, nullable=False
    )
    flag_key: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    hypothesis: Mapped[str] = mapped_column(String(2000), nullable=False)
    primary_metric_key: Mapped[str] = mapped_column(String(128), nullable=False)
    guardrail_keys_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    outcome: Mapped[LearningOutcome] = mapped_column(Enum(LearningOutcome), nullable=False)
    action: Mapped[LearningAction] = mapped_column(Enum(LearningAction), nullable=False)
    summary: Mapped[str] = mapped_column(String(4000), nullable=False)
    tags_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    context_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    report_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    ticket_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class LearningRevision(Base):
    __tablename__ = "learning_revisions"
    __table_args__ = (UniqueConstraint("learning_id", "revision", name="uq_learning_revision"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learning_id: Mapped[str] = mapped_column(ForeignKey("learnings.id"), index=True, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    editor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    snapshot_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
