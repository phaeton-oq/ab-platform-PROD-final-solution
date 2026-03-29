from __future__ import annotations

from datetime import timedelta

from app.models.base import AttributionStatus
from app.repositories.events_repo import EventsRepo
from app.services.metrics_engine import MetricsEngine
from app.utils.time import now_utc


class AttributionService:
    @staticmethod
    def reconcile_pending(db) -> dict[str, int]:
        updated = 0
        expired = 0
        threshold = now_utc() - timedelta(days=7)

        for event in EventsRepo.list_pending(db):
            if EventsRepo.has_exposure(db, event.decision_id):
                event.attribution_status = AttributionStatus.ACCEPTED
                event.error_reason = None
                MetricsEngine.record_event(
                    db,
                    experiment_id=event.experiment_id,
                    variant_key=event.variant_key,
                    event_key=event.event_key,
                    occurred_at=event.occurred_at,
                    props=event.props_json,
                )
                updated += 1
                continue

            if event.occurred_at < threshold:
                event.attribution_status = AttributionStatus.REJECTED_EXPIRED
                event.error_reason = "exposure_not_received_in_7d"
                expired += 1

        db.flush()
        return {"accepted_from_pending": updated, "expired": expired}
