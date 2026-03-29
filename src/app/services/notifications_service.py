from __future__ import annotations

import logging
from datetime import timedelta

from app.core.config import get_settings
from app.models.base import (
    NotificationDeliveryStatus,
    NotificationEventType,
    NotificationSeverity,
)
from app.models.notification import NotificationDelivery
from app.repositories.notifications_repo import NotificationsRepo
from app.utils.time import now_utc

logger = logging.getLogger(__name__)


class NotificationsService:
    _SEVERITY_RANK = {
        NotificationSeverity.INFO: 10,
        NotificationSeverity.WARNING: 20,
        NotificationSeverity.CRITICAL: 30,
    }

    @staticmethod
    def emit_safe(
        db,
        *,
        event_type: NotificationEventType,
        severity: NotificationSeverity,
        title: str,
        message: str,
        experiment_id: str | None = None,
        owner_id: str | None = None,
        flag_key: str | None = None,
        metric_key: str | None = None,
        metadata: dict | None = None,
    ) -> list[NotificationDelivery]:
        try:
            return NotificationsService.emit(
                db,
                event_type=event_type,
                severity=severity,
                title=title,
                message=message,
                experiment_id=experiment_id,
                owner_id=owner_id,
                flag_key=flag_key,
                metric_key=metric_key,
                metadata=metadata or {},
            )
        except Exception:
            logger.exception("notification_emit_failed", extra={"event_type": event_type})
            return []

    @staticmethod
    def emit(
        db,
        *,
        event_type: NotificationEventType,
        severity: NotificationSeverity,
        title: str,
        message: str,
        experiment_id: str | None = None,
        owner_id: str | None = None,
        flag_key: str | None = None,
        metric_key: str | None = None,
        metadata: dict | None = None,
    ) -> list[NotificationDelivery]:
        settings = get_settings()
        if not settings.notifications_enabled:
            return []

        metadata = metadata or {}
        now = now_utc()
        deliveries: list[NotificationDelivery] = []

        rules = NotificationsRepo.list_active_rules_by_event(db, event_type=event_type)
        for rule in rules:
            if not NotificationsService._severity_allowed(
                event_severity=severity, min_severity=rule.severity_min
            ):
                continue
            if not NotificationsService._scope_allowed(
                scope_type=rule.source_scope_type,
                scope_id=rule.source_scope_id,
                experiment_id=experiment_id,
                owner_id=owner_id,
                flag_key=flag_key,
            ):
                continue
            if rule.metric_key and metric_key != rule.metric_key:
                continue

            dedup_key = str(
                metadata.get("dedup_key")
                or f"{event_type}:{experiment_id}:{metric_key}:{title}:{message}"
            )

            if rule.dedup_window_seconds > 0:
                dedup_since = now - timedelta(seconds=rule.dedup_window_seconds)
                recent = NotificationsRepo.list_recent_for_rule_dedup(
                    db,
                    rule_id=rule.id,
                    dedup_key=dedup_key,
                    since_dt=dedup_since,
                )
                if recent:
                    deliveries.append(
                        NotificationsRepo.create_delivery(
                            db,
                            NotificationDelivery(
                                rule_id=rule.id,
                                event_type=event_type,
                                severity=severity,
                                status=NotificationDeliveryStatus.SKIPPED_DEDUP,
                                channel_type=rule.channel_type,
                                channel_target=rule.channel_target,
                                dedup_key=dedup_key,
                                experiment_id=experiment_id,
                                payload_json={
                                    "title": title,
                                    "message": message,
                                    "metadata": metadata,
                                },
                                occurred_at=now,
                                sent_at=now,
                            ),
                        )
                    )
                    continue

            rate_since = now - timedelta(seconds=rule.rate_limit_window_seconds)
            recent_count = NotificationsRepo.count_recent_for_rule(
                db, rule_id=rule.id, since_dt=rate_since
            )
            if recent_count >= rule.rate_limit_count:
                deliveries.append(
                    NotificationsRepo.create_delivery(
                        db,
                        NotificationDelivery(
                            rule_id=rule.id,
                            event_type=event_type,
                            severity=severity,
                            status=NotificationDeliveryStatus.SKIPPED_RATE_LIMIT,
                            channel_type=rule.channel_type,
                            channel_target=rule.channel_target,
                            dedup_key=dedup_key,
                            experiment_id=experiment_id,
                            payload_json={
                                "title": title,
                                "message": message,
                                "metadata": metadata,
                            },
                            occurred_at=now,
                            sent_at=now,
                        ),
                    )
                )
                continue

            status = NotificationDeliveryStatus.SENT
            error_text = None
            if settings.notifications_dry_run:
                status = NotificationDeliveryStatus.DRY_RUN
            else:
                try:
                    NotificationsService._dispatch(
                        channel_type=rule.channel_type.value,
                        channel_target=rule.channel_target,
                        text=f"[{severity}] {title}\n{message}",
                    )
                    status = NotificationDeliveryStatus.SENT
                except Exception as exc:
                    status = NotificationDeliveryStatus.FAILED
                    error_text = str(exc)

            deliveries.append(
                NotificationsRepo.create_delivery(
                    db,
                    NotificationDelivery(
                        rule_id=rule.id,
                        event_type=event_type,
                        severity=severity,
                        status=status,
                        channel_type=rule.channel_type,
                        channel_target=rule.channel_target,
                        dedup_key=dedup_key,
                        experiment_id=experiment_id,
                        payload_json={"title": title, "message": message, "metadata": metadata},
                        error_text=error_text,
                        occurred_at=now,
                        sent_at=now,
                    ),
                )
            )

        return deliveries

    @staticmethod
    def _severity_allowed(
        *, event_severity: NotificationSeverity, min_severity: NotificationSeverity
    ):
        return (
            NotificationsService._SEVERITY_RANK[event_severity]
            >= NotificationsService._SEVERITY_RANK[min_severity]
        )

    @staticmethod
    def _scope_allowed(
        *,
        scope_type: str,
        scope_id: str | None,
        experiment_id: str | None,
        owner_id: str | None,
        flag_key: str | None,
    ) -> bool:
        if scope_type == "all":
            return True
        if scope_type == "experiment":
            return scope_id is not None and scope_id == experiment_id
        if scope_type == "owner":
            return scope_id is not None and scope_id == owner_id
        if scope_type == "flag":
            return scope_id is not None and scope_id == flag_key
        return False

    @staticmethod
    def _dispatch(*, channel_type: str, channel_target: str, text: str) -> None:
        # Network calls are intentionally not performed in MVP demo mode.
        # The method is kept as extension point for real integrations.
        logger.info(
            "notification_dispatch",
            extra={
                "channel_type": channel_type,
                "channel_target": channel_target,
                "text_preview": text[:120],
            },
        )
