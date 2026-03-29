from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event_type import EventType


class EventCatalogRepo:
    @staticmethod
    def get_by_key(db: Session, key: str) -> EventType | None:
        stmt = select(EventType).where(EventType.key == key)
        return db.scalar(stmt)

    @staticmethod
    def list(db: Session) -> list[EventType]:
        stmt = select(EventType).order_by(EventType.key.asc())
        return list(db.scalars(stmt))

    @staticmethod
    def create(db: Session, row: EventType) -> EventType:
        db.add(row)
        db.flush()
        return row
