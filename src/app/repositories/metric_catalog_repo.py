from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metric import Metric


class MetricCatalogRepo:
    @staticmethod
    def get_by_key(db: Session, key: str) -> Metric | None:
        stmt = select(Metric).where(Metric.key == key)
        return db.scalar(stmt)

    @staticmethod
    def list(db: Session) -> list[Metric]:
        stmt = select(Metric).order_by(Metric.key.asc())
        return list(db.scalars(stmt))

    @staticmethod
    def create(db: Session, row: Metric) -> Metric:
        db.add(row)
        db.flush()
        return row
