from __future__ import annotations

from app.repositories.reports_repo import ReportsRepo
from app.utils.time import iso_hour_bucket


class MetricsEngine:
    @staticmethod
    def record_event(
        db,
        *,
        experiment_id: str | None,
        variant_key: str | None,
        event_key: str,
        occurred_at,
        props: dict,
    ) -> None:
        if not experiment_id or not variant_key:
            return

        bucket = iso_hour_bucket(occurred_at)
        ReportsRepo.upsert_increment(
            db,
            experiment_id=experiment_id,
            variant_key=variant_key,
            metric_key=f"event_count:{event_key}",
            bucket_start=bucket,
            delta=1.0,
        )

        latency_value = props.get("latency_ms")
        if isinstance(latency_value, (int, float)):
            ReportsRepo.upsert_increment(
                db,
                experiment_id=experiment_id,
                variant_key=variant_key,
                metric_key="latency_sum",
                bucket_start=bucket,
                delta=float(latency_value),
            )
            ReportsRepo.upsert_increment(
                db,
                experiment_id=experiment_id,
                variant_key=variant_key,
                metric_key="latency_count",
                bucket_start=bucket,
                delta=1.0,
            )
