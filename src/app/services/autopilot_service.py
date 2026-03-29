from __future__ import annotations

from datetime import timedelta, timezone
from math import floor

from app.core.config import get_settings
from app.core.errors import ConflictError, NotFoundError, ValidationFailure
from app.models.autopilot import AutopilotDecisionLog, AutopilotPlan
from app.models.base import (
    AutopilotDecisionType,
    AutopilotMode,
    AutopilotSafetyAction,
    ExperimentOutcome,
    ExperimentStatus,
)
from app.repositories.autopilot_repo import AutopilotRepo
from app.repositories.events_repo import EventsRepo
from app.repositories.experiments_repo import ExperimentsRepo
from app.utils.time import now_utc


class AutopilotService:
    @staticmethod
    def _as_utc(dt):
        if dt is None:
            return None
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    @staticmethod
    def _validate_steps(steps: list[int]) -> list[int]:
        if not steps:
            raise ValidationFailure("autopilot steps cannot be empty")
        normalized = [int(item) for item in steps]
        if any(item <= 0 or item > 100 for item in normalized):
            raise ValidationFailure("autopilot steps must be between 1 and 100")
        if sorted(normalized) != normalized:
            raise ValidationFailure("autopilot steps must be sorted ascending")
        return normalized

    @staticmethod
    def _pick_current_index(*, steps: list[int], current_traffic: int) -> int:
        if current_traffic in steps:
            return steps.index(current_traffic)
        return 0

    @staticmethod
    def _rescale_variants(variants: list[dict], *, total: int) -> list[dict]:
        old_total = sum(max(int(item.get("weight_pct", 0)), 0) for item in variants)
        if old_total <= 0:
            return variants

        floors: list[int] = []
        fractions: list[tuple[float, int]] = []
        for idx, variant in enumerate(variants):
            old_weight = max(int(variant.get("weight_pct", 0)), 0)
            raw = (total * old_weight) / old_total
            whole = floor(raw)
            floors.append(whole)
            fractions.append((raw - whole, idx))

        remainder = total - sum(floors)
        fractions.sort(reverse=True)
        for i in range(max(remainder, 0)):
            floors[fractions[i % len(fractions)][1]] += 1

        out: list[dict] = []
        for idx, variant in enumerate(variants):
            copy = dict(variant)
            copy["weight_pct"] = int(floors[idx])
            out.append(copy)
        return out

    @staticmethod
    def _add_log(
        db,
        *,
        plan: AutopilotPlan,
        decision_type: AutopilotDecisionType,
        from_step: int | None,
        to_step: int | None,
        reason: str,
        metrics: dict,
        created_by: str | None = None,
    ) -> AutopilotDecisionLog:
        return AutopilotRepo.add_log(
            db,
            AutopilotDecisionLog(
                plan_id=plan.id,
                experiment_id=plan.experiment_id,
                decision_type=decision_type,
                from_step=from_step,
                to_step=to_step,
                reason=reason,
                metrics_json=metrics,
                created_by=created_by,
            ),
        )

    @staticmethod
    def upsert_plan(db, *, experiment_id: str, actor, payload) -> AutopilotPlan:
        experiment = ExperimentsRepo.get(db, experiment_id)
        if experiment is None:
            raise NotFoundError("experiment not found")

        steps = AutopilotService._validate_steps(payload.steps)
        plan = AutopilotRepo.get_plan_by_experiment(db, experiment_id)
        if plan is None:
            plan = AutopilotPlan(
                experiment_id=experiment_id,
                mode=payload.mode,
                is_enabled=False,
                steps_json=steps,
                current_step_index=AutopilotService._pick_current_index(
                    steps=steps, current_traffic=experiment.traffic_allocation_pct
                ),
                min_step_minutes=payload.min_step_minutes,
                min_exposures_total=payload.min_exposures_total,
                min_exposures_per_variant=payload.min_exposures_per_variant,
                max_error_rate=payload.max_error_rate,
                max_latency_avg=payload.max_latency_avg,
                safety_action=payload.safety_action,
                created_by=actor.id,
            )
        else:
            plan.mode = payload.mode
            plan.steps_json = steps
            plan.current_step_index = min(plan.current_step_index, len(steps) - 1)
            plan.min_step_minutes = payload.min_step_minutes
            plan.min_exposures_total = payload.min_exposures_total
            plan.min_exposures_per_variant = payload.min_exposures_per_variant
            plan.max_error_rate = payload.max_error_rate
            plan.max_latency_avg = payload.max_latency_avg
            plan.safety_action = payload.safety_action

        AutopilotRepo.save_plan(db, plan)
        return plan

    @staticmethod
    def get_plan(db, *, experiment_id: str) -> AutopilotPlan:
        plan = AutopilotRepo.get_plan_by_experiment(db, experiment_id)
        if plan is None:
            raise NotFoundError("autopilot plan not found")
        return plan

    @staticmethod
    def start(db, *, experiment_id: str, actor) -> AutopilotPlan:
        plan = AutopilotService.get_plan(db, experiment_id=experiment_id)
        experiment = ExperimentsRepo.get(db, experiment_id)
        if experiment is None:
            raise NotFoundError("experiment not found")
        if experiment.status != ExperimentStatus.RUNNING:
            raise ConflictError("autopilot can be started only for running experiment")

        plan.is_enabled = True
        plan.mode = AutopilotMode.AUTO
        now = now_utc()
        plan.last_transition_at = plan.last_transition_at or now
        plan.last_evaluated_at = now
        AutopilotService._add_log(
            db,
            plan=plan,
            decision_type=AutopilotDecisionType.STARTED,
            from_step=plan.current_step_index,
            to_step=plan.current_step_index,
            reason="autopilot_started",
            metrics={},
            created_by=actor.id,
        )
        db.flush()
        return plan

    @staticmethod
    def stop(db, *, experiment_id: str, actor) -> AutopilotPlan:
        plan = AutopilotService.get_plan(db, experiment_id=experiment_id)
        plan.is_enabled = False
        plan.mode = AutopilotMode.MANUAL
        AutopilotService._add_log(
            db,
            plan=plan,
            decision_type=AutopilotDecisionType.STOPPED,
            from_step=plan.current_step_index,
            to_step=plan.current_step_index,
            reason="autopilot_stopped",
            metrics={},
            created_by=actor.id,
        )
        db.flush()
        return plan

    @staticmethod
    def override_step(
        db, *, experiment_id: str, actor, target_step_index: int, reason: str
    ) -> AutopilotPlan:
        plan = AutopilotService.get_plan(db, experiment_id=experiment_id)
        experiment = ExperimentsRepo.get(db, experiment_id)
        if experiment is None:
            raise NotFoundError("experiment not found")
        if target_step_index >= len(plan.steps_json):
            raise ValidationFailure("target_step_index is out of range")

        from_idx = plan.current_step_index
        plan.current_step_index = target_step_index
        new_traffic = plan.steps_json[target_step_index]
        experiment.traffic_allocation_pct = new_traffic
        experiment.variants_json = AutopilotService._rescale_variants(
            experiment.variants_json, total=new_traffic
        )
        plan.last_transition_at = now_utc()

        AutopilotService._add_log(
            db,
            plan=plan,
            decision_type=AutopilotDecisionType.MANUAL_OVERRIDE,
            from_step=from_idx,
            to_step=target_step_index,
            reason=reason,
            metrics={"traffic_allocation_pct": new_traffic},
            created_by=actor.id,
        )
        db.flush()
        return plan

    @staticmethod
    def _collect_metrics(db, *, experiment_id: str, window_minutes: int) -> dict:
        now = now_utc()
        from_dt = now - timedelta(minutes=window_minutes)
        events = EventsRepo.list_for_experiment_window(
            db, experiment_id=experiment_id, from_dt=from_dt, to_dt=now
        )

        exposures = [event for event in events if event.event_key == "exposure"]
        errors = [event for event in events if event.event_key == "error"]
        latency_values = [
            float(event.props_json.get("latency_ms"))
            for event in events
            if isinstance(event.props_json.get("latency_ms"), (int, float))
        ]

        exposures_per_variant: dict[str, int] = {}
        for event in exposures:
            if not event.variant_key:
                continue
            exposures_per_variant[event.variant_key] = (
                exposures_per_variant.get(event.variant_key, 0) + 1
            )

        exposure_total = len(exposures)
        error_rate = float(len(errors) / exposure_total) if exposure_total > 0 else 0.0
        latency_avg = float(sum(latency_values) / len(latency_values)) if latency_values else 0.0

        return {
            "window_minutes": window_minutes,
            "exposure_total": exposure_total,
            "error_count": len(errors),
            "error_rate": error_rate,
            "latency_avg": latency_avg,
            "exposures_per_variant": exposures_per_variant,
        }

    @staticmethod
    def _evaluate_plan(db, *, plan: AutopilotPlan) -> dict:
        now = now_utc()
        experiment = ExperimentsRepo.get(db, plan.experiment_id)
        if experiment is None:
            return {"experiment_id": plan.experiment_id, "decision": "missing_experiment"}

        plan.last_evaluated_at = now
        metrics = AutopilotService._collect_metrics(
            db, experiment_id=plan.experiment_id, window_minutes=plan.min_step_minutes
        )

        if experiment.status != ExperimentStatus.RUNNING:
            AutopilotService._add_log(
                db,
                plan=plan,
                decision_type=AutopilotDecisionType.HOLD,
                from_step=plan.current_step_index,
                to_step=plan.current_step_index,
                reason="experiment_not_running",
                metrics=metrics,
            )
            return {"experiment_id": experiment.id, "decision": "hold_not_running"}

        if plan.last_transition_at is not None:
            last_transition = AutopilotService._as_utc(plan.last_transition_at)
            if now < last_transition + timedelta(minutes=plan.min_step_minutes):
                AutopilotService._add_log(
                    db,
                    plan=plan,
                    decision_type=AutopilotDecisionType.HOLD,
                    from_step=plan.current_step_index,
                    to_step=plan.current_step_index,
                    reason="min_step_window_not_reached",
                    metrics=metrics,
                )
                return {"experiment_id": experiment.id, "decision": "hold_window"}

        if metrics["exposure_total"] < plan.min_exposures_total:
            AutopilotService._add_log(
                db,
                plan=plan,
                decision_type=AutopilotDecisionType.HOLD,
                from_step=plan.current_step_index,
                to_step=plan.current_step_index,
                reason="insufficient_total_exposures",
                metrics=metrics,
            )
            return {"experiment_id": experiment.id, "decision": "hold_insufficient_total"}

        variant_keys = [item["key"] for item in experiment.variants_json]
        for key in variant_keys:
            count = int(metrics["exposures_per_variant"].get(key, 0))
            if count < plan.min_exposures_per_variant:
                AutopilotService._add_log(
                    db,
                    plan=plan,
                    decision_type=AutopilotDecisionType.HOLD,
                    from_step=plan.current_step_index,
                    to_step=plan.current_step_index,
                    reason=f"insufficient_exposures_variant:{key}",
                    metrics=metrics,
                )
                return {
                    "experiment_id": experiment.id,
                    "decision": "hold_insufficient_variant",
                    "variant": key,
                }

        if (
            metrics["error_rate"] > plan.max_error_rate
            or metrics["latency_avg"] > plan.max_latency_avg
        ):
            original_step = plan.current_step_index
            if plan.safety_action == AutopilotSafetyAction.PAUSE:
                experiment.status = ExperimentStatus.PAUSED
                decision_type = AutopilotDecisionType.PAUSE
                plan.is_enabled = False
                to_step = original_step
            elif plan.safety_action == AutopilotSafetyAction.ROLLBACK_TO_CONTROL:
                experiment.status = ExperimentStatus.COMPLETED
                experiment.outcome = ExperimentOutcome.ROLLBACK
                experiment.outcome_comment = "autopilot rollback_to_control"
                decision_type = AutopilotDecisionType.ROLLBACK_TO_CONTROL
                plan.is_enabled = False
                to_step = original_step
            else:
                from_idx = original_step
                to_idx = max(0, from_idx - 1)
                if to_idx == from_idx:
                    experiment.status = ExperimentStatus.PAUSED
                    decision_type = AutopilotDecisionType.PAUSE
                    plan.is_enabled = False
                    to_step = to_idx
                else:
                    plan.current_step_index = to_idx
                    new_traffic = int(plan.steps_json[to_idx])
                    experiment.traffic_allocation_pct = new_traffic
                    experiment.variants_json = AutopilotService._rescale_variants(
                        experiment.variants_json, total=new_traffic
                    )
                    plan.last_transition_at = now
                    decision_type = AutopilotDecisionType.STEP_BACK
                    to_step = to_idx

            AutopilotService._add_log(
                db,
                plan=plan,
                decision_type=decision_type,
                from_step=original_step,
                to_step=to_step,
                reason="safety_gate_failed",
                metrics=metrics,
            )
            return {"experiment_id": experiment.id, "decision": decision_type.value}

        if plan.current_step_index >= len(plan.steps_json) - 1:
            AutopilotService._add_log(
                db,
                plan=plan,
                decision_type=AutopilotDecisionType.HOLD,
                from_step=plan.current_step_index,
                to_step=plan.current_step_index,
                reason="max_step_reached",
                metrics=metrics,
            )
            return {"experiment_id": experiment.id, "decision": "hold_max_step"}

        from_idx = plan.current_step_index
        to_idx = from_idx + 1
        new_traffic = int(plan.steps_json[to_idx])
        plan.current_step_index = to_idx
        plan.last_transition_at = now

        experiment.traffic_allocation_pct = new_traffic
        experiment.variants_json = AutopilotService._rescale_variants(
            experiment.variants_json, total=new_traffic
        )

        AutopilotService._add_log(
            db,
            plan=plan,
            decision_type=AutopilotDecisionType.STEP_UP,
            from_step=from_idx,
            to_step=to_idx,
            reason="gates_passed",
            metrics={**metrics, "new_traffic_allocation_pct": new_traffic},
        )
        return {"experiment_id": experiment.id, "decision": "step_up", "to_step": to_idx}

    @staticmethod
    def evaluate_for_experiment(db, *, experiment_id: str) -> dict:
        plan = AutopilotService.get_plan(db, experiment_id=experiment_id)
        if not plan.is_enabled or plan.mode != AutopilotMode.AUTO:
            return {"experiment_id": experiment_id, "decision": "autopilot_disabled"}
        return AutopilotService._evaluate_plan(db, plan=plan)

    @staticmethod
    def evaluate_all(db) -> list[dict]:
        if not get_settings().autopilot_enabled:
            return []
        out: list[dict] = []
        for plan in AutopilotRepo.list_enabled_auto_plans(db):
            out.append(AutopilotService._evaluate_plan(db, plan=plan))
        return out
