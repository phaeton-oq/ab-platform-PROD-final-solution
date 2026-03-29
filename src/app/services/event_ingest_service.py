from __future__ import annotations

from app.core.config import get_settings
from app.core.errors import ValidationFailure
from app.models.base import AttributionStatus, NotificationEventType, NotificationSeverity
from app.models.event import Event
from app.observability.metrics import EVENTS_ACCEPTED_TOTAL
from app.repositories.decisions_repo import DecisionsRepo
from app.repositories.event_catalog_repo import EventCatalogRepo
from app.repositories.events_repo import EventsRepo
from app.services.metrics_engine import MetricsEngine
from app.services.notifications_service import NotificationsService


class EventIngestService:
    @staticmethod
    def ingest_batch(db, payload) -> dict:
        max_size = get_settings().events_batch_max_size
        if len(payload.events) > max_size:
            raise ValidationFailure(
                "events batch is too large",
                details={"max_size": max_size, "received": len(payload.events)},
            )

        accepted = 0
        duplicates = 0
        rejected = 0
        errors: list[dict] = []

        for idx, item in enumerate(payload.events):
            if EventsRepo.exists_event_id(db, item.event_id):
                duplicates += 1
                continue

            event_type = EventCatalogRepo.get_by_key(db, item.event_key)
            if event_type is None or event_type.is_archived:
                rejected += 1
                errors.append(
                    {"index": idx, "event_id": item.event_id, "error": "unknown_event_type"}
                )
                continue

            missing_required = [
                key for key in event_type.required_props_json if key not in item.props
            ]
            if missing_required:
                rejected += 1
                errors.append(
                    {
                        "index": idx,
                        "event_id": item.event_id,
                        "error": "missing_required_props",
                        "details": {"required": missing_required},
                    }
                )
                continue

            decision = DecisionsRepo.get(db, item.decision_id)
            if decision is None:
                rejected += 1
                errors.append(
                    {"index": idx, "event_id": item.event_id, "error": "unknown_decision_id"}
                )
                continue

            status = AttributionStatus.ACCEPTED
            error_reason = None
            if event_type.requires_exposure and item.event_key != "exposure":
                if not EventsRepo.has_exposure(db, item.decision_id):
                    status = AttributionStatus.PENDING
                    error_reason = "waiting_exposure"

            row = Event(
                event_id=item.event_id,
                decision_id=item.decision_id,
                experiment_id=decision.experiment_id,
                variant_key=decision.variant_key,
                subject_id=decision.subject_id,
                event_key=item.event_key,
                occurred_at=item.occurred_at,
                props_json=item.props,
                attribution_status=status,
                error_reason=error_reason,
            )
            EventsRepo.create(db, row)

            if status == AttributionStatus.ACCEPTED:
                accepted += 1
                EVENTS_ACCEPTED_TOTAL.inc()
                MetricsEngine.record_event(
                    db,
                    experiment_id=row.experiment_id,
                    variant_key=row.variant_key,
                    event_key=row.event_key,
                    occurred_at=row.occurred_at,
                    props=row.props_json,
                )
            else:
                accepted += 1

        total_received = len(payload.events)
        if total_received >= get_settings().notifications_dq_alert_min_batch:
            rejected_ratio = (rejected / total_received) if total_received else 0.0
            if rejected_ratio >= get_settings().notifications_dq_alert_reject_ratio:
                NotificationsService.emit_safe(
                    db,
                    event_type=NotificationEventType.DATA_QUALITY_ALERT,
                    severity=NotificationSeverity.WARNING,
                    title="Data quality alert",
                    message=(
                        f"High rejected ratio in events batch: {rejected}/{total_received} "
                        f"({rejected_ratio:.2%})"
                    ),
                    metadata={
                        "received": total_received,
                        "rejected": rejected,
                        "duplicates": duplicates,
                        "accepted": accepted,
                        "rejected_ratio": rejected_ratio,
                        "dedup_key": f"dq_alert:{total_received}:{rejected}:{duplicates}",
                    },
                )

        return {
            "accepted": accepted,
            "duplicates": duplicates,
            "rejected": rejected,
            "errors": errors,
        }
