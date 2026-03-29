from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.base import (
    NotificationChannelType,
    NotificationDeliveryStatus,
    NotificationEventType,
    NotificationSeverity,
)


class NotificationRuleCreate(BaseModel):
    event_type: NotificationEventType
    severity_min: NotificationSeverity = NotificationSeverity.INFO
    source_scope_type: str = "all"
    source_scope_id: str | None = None
    metric_key: str | None = None
    channel_type: NotificationChannelType
    channel_target: str
    environment: str = "all"
    rate_limit_count: int = Field(default=1, ge=1, le=1000)
    rate_limit_window_seconds: int = Field(default=300, ge=1, le=86_400)
    dedup_window_seconds: int = Field(default=300, ge=0, le=86_400)
    template_json: dict = Field(default_factory=dict)


class NotificationRuleUpdate(BaseModel):
    severity_min: NotificationSeverity | None = None
    source_scope_type: str | None = None
    source_scope_id: str | None = None
    metric_key: str | None = None
    channel_target: str | None = None
    environment: str | None = None
    rate_limit_count: int | None = Field(default=None, ge=1, le=1000)
    rate_limit_window_seconds: int | None = Field(default=None, ge=1, le=86_400)
    dedup_window_seconds: int | None = Field(default=None, ge=0, le=86_400)
    template_json: dict | None = None
    is_active: bool | None = None


class NotificationRuleResponse(BaseModel):
    id: str
    event_type: NotificationEventType
    severity_min: NotificationSeverity
    source_scope_type: str
    source_scope_id: str | None
    metric_key: str | None
    channel_type: NotificationChannelType
    channel_target: str
    environment: str
    rate_limit_count: int
    rate_limit_window_seconds: int
    dedup_window_seconds: int
    is_active: bool
    template_json: dict


class NotificationDeliveryResponse(BaseModel):
    id: int
    rule_id: str | None
    event_type: NotificationEventType
    severity: NotificationSeverity
    status: NotificationDeliveryStatus
    channel_type: NotificationChannelType
    channel_target: str
    dedup_key: str
    experiment_id: str | None
    payload_json: dict
    error_text: str | None
    occurred_at: datetime
    sent_at: datetime


class NotificationTestRequest(BaseModel):
    event_type: NotificationEventType = NotificationEventType.TEST
    severity: NotificationSeverity = NotificationSeverity.INFO
    title: str = "notification test"
    message: str = "test message"
    experiment_id: str | None = None
    metadata: dict = Field(default_factory=dict)
