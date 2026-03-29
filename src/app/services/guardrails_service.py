from __future__ import annotations

from datetime import timedelta

from app.core.errors import NotFoundError
from app.models.aggregates import GuardrailRule
from app.models.base import (
    ExperimentOutcome,
    ExperimentStatus,
    GuardrailAction,
    NotificationEventType,
    NotificationSeverity,
)
from app.models.guardrail_trigger import GuardrailTrigger
from app.repositories.events_repo import EventsRepo
from app.repositories.experiments_repo import ExperimentsRepo
from app.repositories.guardrails_repo import GuardrailsRepo
from app.repositories.metric_catalog_repo import MetricCatalogRepo
from app.services.notifications_service import NotificationsService
from app.utils.time import now_utc


class GuardrailsService:
    @staticmethod
    def _compute_metric(db, *, experiment_id: str, metric_key: str, from_dt, to_dt) -> float:
        metric = MetricCatalogRepo.get_by_key(db, metric_key)
        events = EventsRepo.list_for_experiment_window(
            db,
            experiment_id=experiment_id,
            from_dt=from_dt,
            to_dt=to_dt,
        )

        if metric is None:
            return 0.0

        formula = metric.formula_json
        kind = formula.get("kind", "event_count")
        if kind == "event_count":
            event_key = formula.get("event_key")
            return float(sum(1 for event in events if event.event_key == event_key))

        if kind == "rate":
            num_key = formula.get("numerator_event")
            den_key = formula.get("denominator_event")
            num = sum(1 for event in events if event.event_key == num_key)
            den = sum(1 for event in events if event.event_key == den_key)
            return float(num / den) if den > 0 else 0.0

        if kind == "latency_avg":
            values = [
                float(event.props_json.get("latency_ms"))
                for event in events
                if isinstance(event.props_json.get("latency_ms"), (int, float))
            ]
            return float(sum(values) / len(values)) if values else 0.0

        return 0.0

    @staticmethod
    def evaluate_all(db) -> list[dict]:
        out: list[dict] = []
        now = now_utc()

        for rule, experiment in GuardrailsRepo.list_active_rules_for_running_experiments(db):
            from_dt = now - timedelta(minutes=rule.window_minutes)
            actual_value = GuardrailsService._compute_metric(
                db,
                experiment_id=experiment.id,
                metric_key=rule.metric_key,
                from_dt=from_dt,
                to_dt=now,
            )

            if actual_value <= rule.threshold:
                continue

            if rule.action == GuardrailAction.PAUSE:
                experiment.status = ExperimentStatus.PAUSED
            else:
                experiment.status = ExperimentStatus.COMPLETED
                experiment.outcome = ExperimentOutcome.ROLLBACK
                experiment.outcome_comment = "auto rollback by guardrail"

            trigger = GuardrailTrigger(
                experiment_id=experiment.id,
                metric_key=rule.metric_key,
                threshold=rule.threshold,
                window_minutes=rule.window_minutes,
                action=rule.action,
                actual_value=actual_value,
            )
            GuardrailsRepo.add_trigger(db, trigger)
            NotificationsService.emit_safe(
                db,
                event_type=NotificationEventType.GUARDRAIL_TRIGGERED,
                severity=NotificationSeverity.CRITICAL,
                title="Guardrail triggered",
                message=(
                    f"Experiment {experiment.id}: metric {rule.metric_key}={actual_value:.4f} "
                    f"exceeded threshold {rule.threshold}"
                ),
                experiment_id=experiment.id,
                owner_id=experiment.owner_id,
                metric_key=rule.metric_key,
                metadata={
                    "threshold": rule.threshold,
                    "actual_value": actual_value,
                    "action": rule.action,
                    "dedup_key": f"guardrail:{experiment.id}:{rule.metric_key}:{rule.window_minutes}",
                },
            )
            out.append(
                {
                    "experiment_id": experiment.id,
                    "metric_key": rule.metric_key,
                    "actual": actual_value,
                    "threshold": rule.threshold,
                    "action": rule.action,
                }
            )

        db.flush()
        return out

    @staticmethod
    def create_rule(db, *, experiment_id: str, payload) -> GuardrailRule:
        experiment = ExperimentsRepo.get(db, experiment_id)
        if experiment is None:
            raise NotFoundError("experiment not found")

        row = GuardrailRule(
            experiment_id=experiment_id,
            metric_key=payload.metric_key,
            threshold=payload.threshold,
            window_minutes=payload.window_minutes,
            action=payload.action,
            is_active=True,
        )
        GuardrailsRepo.create_rule(db, row)
        return row
