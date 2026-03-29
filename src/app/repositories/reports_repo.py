from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.aggregates import Aggregate


class ReportsRepo:
    @staticmethod
    def get_aggregate(
        db: Session,
        *,
        experiment_id: str,
        variant_key: str,
        metric_key: str,
        bucket_start: str,
    ) -> Aggregate | None:
        stmt = select(Aggregate).where(
            Aggregate.experiment_id == experiment_id,
            Aggregate.variant_key == variant_key,
            Aggregate.metric_key == metric_key,
            Aggregate.bucket_start == bucket_start,
        )
        return db.scalar(stmt)

    @staticmethod
    def upsert_increment(
        db: Session,
        *,
        experiment_id: str,
        variant_key: str,
        metric_key: str,
        bucket_start: str,
        delta: float,
    ) -> Aggregate:
        row = ReportsRepo.get_aggregate(
            db,
            experiment_id=experiment_id,
            variant_key=variant_key,
            metric_key=metric_key,
            bucket_start=bucket_start,
        )
        if row is None:
            row = Aggregate(
                experiment_id=experiment_id,
                variant_key=variant_key,
                metric_key=metric_key,
                bucket_start=bucket_start,
                value=0.0,
            )
            db.add(row)
            db.flush()

        row.value += float(delta)
        db.flush()
        return row

    @staticmethod
    def list_for_window(
        db: Session,
        *,
        experiment_id: str,
        from_bucket: str,
        to_bucket: str,
    ) -> list[Aggregate]:
        stmt = select(Aggregate).where(
            Aggregate.experiment_id == experiment_id,
            Aggregate.bucket_start >= from_bucket,
            Aggregate.bucket_start < to_bucket,
        )
        return list(db.scalars(stmt))
