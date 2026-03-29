from __future__ import annotations

from datetime import datetime

from sqlalchemy import asc, select
from sqlalchemy.orm import Session

from app.models.base import AttributionStatus
from app.models.event import Event


class EventsRepo:
    @staticmethod
    def exists_event_id(db: Session, event_id: str) -> bool:
        stmt = select(Event.id).where(Event.event_id == event_id)
        return db.scalar(stmt) is not None

    @staticmethod
    def create(db: Session, event: Event) -> Event:
        db.add(event)
        db.flush()
        return event

    @staticmethod
    def has_exposure(db: Session, decision_id: str) -> bool:
        stmt = select(Event.id).where(
            Event.decision_id == decision_id,
            Event.event_key == "exposure",
            Event.attribution_status == AttributionStatus.ACCEPTED,
        )
        return db.scalar(stmt) is not None

    @staticmethod
    def list_pending(db: Session) -> list[Event]:
        stmt = (
            select(Event)
            .where(Event.attribution_status == AttributionStatus.PENDING)
            .order_by(asc(Event.id))
        )
        return list(db.scalars(stmt))

    @staticmethod
    def list_for_experiment_window(
        db: Session,
        *,
        experiment_id: str,
        from_dt: datetime,
        to_dt: datetime,
    ) -> list[Event]:
        stmt = select(Event).where(
            Event.experiment_id == experiment_id,
            Event.occurred_at >= from_dt,
            Event.occurred_at < to_dt,
            Event.attribution_status == AttributionStatus.ACCEPTED,
        )
        return list(db.scalars(stmt))
