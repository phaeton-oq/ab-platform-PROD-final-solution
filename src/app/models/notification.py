from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    Base,
    NotificationChannelType,
    NotificationDeliveryStatus,
    NotificationEventType,
    NotificationSeverity,
    TimestampMixin,
    generate_uuid,
    utcnow,
)


class NotificationRule(Base, TimestampMixin):
    __tablename__ = "notification_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    event_type: Mapped[NotificationEventType] = mapped_column(
        Enum(NotificationEventType), index=True, nullable=False
    )
    severity_min: Mapped[NotificationSeverity] = mapped_column(
        Enum(NotificationSeverity), default=NotificationSeverity.INFO, nullable=False
    )
    source_scope_type: Mapped[str] = mapped_column(String(32), default="all", nullable=False)
    source_scope_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    metric_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    channel_type: Mapped[NotificationChannelType] = mapped_column(
        Enum(NotificationChannelType), nullable=False
    )
    channel_target: Mapped[str] = mapped_column(String(255), nullable=False)
    environment: Mapped[str] = mapped_column(String(32), default="all", nullable=False)
    rate_limit_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    rate_limit_window_seconds: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    dedup_window_seconds: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    template_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class NotificationDelivery(Base, TimestampMixin):
    __tablename__ = "notification_deliveries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_id: Mapped[str | None] = mapped_column(ForeignKey("notification_rules.id"), index=True)
    event_type: Mapped[NotificationEventType] = mapped_column(
        Enum(NotificationEventType), index=True, nullable=False
    )
    severity: Mapped[NotificationSeverity] = mapped_column(
        Enum(NotificationSeverity), nullable=False
    )
    status: Mapped[NotificationDeliveryStatus] = mapped_column(
        Enum(NotificationDeliveryStatus), index=True, nullable=False
    )
    channel_type: Mapped[NotificationChannelType] = mapped_column(
        Enum(NotificationChannelType), nullable=False
    )
    channel_target: Mapped[str] = mapped_column(String(255), nullable=False)
    dedup_key: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    experiment_id: Mapped[str | None] = mapped_column(ForeignKey("experiments.id"), nullable=True)
    payload_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    error_text: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
