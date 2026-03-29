from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

JSONType = dict[str, Any]


class Role(StrEnum):
    ADMIN = "admin"
    EXPERIMENTER = "experimenter"
    APPROVER = "approver"
    VIEWER = "viewer"


class FlagValueType(StrEnum):
    STRING = "string"
    NUMBER = "number"
    BOOL = "bool"


class ExperimentStatus(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"
    REJECTED = "rejected"


class ReviewDecision(StrEnum):
    APPROVE = "approve"
    REQUEST_CHANGES = "request_changes"
    REJECT = "reject"


class ExperimentOutcome(StrEnum):
    ROLLOUT = "rollout"
    ROLLBACK = "rollback"
    NO_EFFECT = "no_effect"


class GuardrailAction(StrEnum):
    PAUSE = "pause"
    ROLLBACK_TO_CONTROL = "rollback_to_control"


class NotificationEventType(StrEnum):
    EXPERIMENT_STARTED = "experiment_started"
    EXPERIMENT_PAUSED = "experiment_paused"
    EXPERIMENT_RESUMED = "experiment_resumed"
    EXPERIMENT_COMPLETED = "experiment_completed"
    GUARDRAIL_TRIGGERED = "guardrail_triggered"
    DATA_QUALITY_ALERT = "data_quality_alert"
    TEST = "test"


class NotificationSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class NotificationChannelType(StrEnum):
    TELEGRAM = "telegram"
    SLACK = "slack"
    WEBHOOK = "webhook"


class NotificationDeliveryStatus(StrEnum):
    SENT = "sent"
    DRY_RUN = "dry_run"
    SKIPPED_DEDUP = "skipped_dedup"
    SKIPPED_RATE_LIMIT = "skipped_rate_limit"
    FAILED = "failed"


class DecisionSource(StrEnum):
    DEFAULT = "default"
    EXPERIMENT = "experiment"


class AttributionStatus(StrEnum):
    ACCEPTED = "accepted"
    PENDING = "pending"
    REJECTED_EXPIRED = "rejected_expired"
    REJECTED_INVALID = "rejected_invalid"


class LearningOutcome(StrEnum):
    ROLLOUT = "rollout"
    ROLLBACK = "rollback"
    NO_EFFECT = "no_effect"


class LearningAction(StrEnum):
    ROLLOUT = "rollout"
    ROLLBACK = "rollback"
    CONTINUE = "continue"
    REPEAT = "repeat"


class AutopilotMode(StrEnum):
    MANUAL = "manual"
    AUTO = "auto"


class AutopilotSafetyAction(StrEnum):
    PAUSE = "pause"
    ROLLBACK_TO_CONTROL = "rollback_to_control"
    STEP_BACK = "step_back"


class AutopilotDecisionType(StrEnum):
    STARTED = "started"
    STOPPED = "stopped"
    STEP_UP = "step_up"
    HOLD = "hold"
    PAUSE = "pause"
    ROLLBACK_TO_CONTROL = "rollback_to_control"
    STEP_BACK = "step_back"
    MANUAL_OVERRIDE = "manual_override"


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def generate_uuid() -> str:
    return str(uuid4())


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )
