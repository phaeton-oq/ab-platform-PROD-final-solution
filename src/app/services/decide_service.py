from __future__ import annotations

from app.models.base import DecisionSource
from app.models.decision import Decision
from app.repositories.decisions_repo import DecisionsRepo
from app.repositories.experiments_repo import ExperimentsRepo
from app.repositories.flags_repo import FlagsRepo
from app.services.bucketing_service import BucketingService
from app.services.targeting_service import TargetingService
from app.services.user_protection_service import UserProtectionService


class DecideService:
    @staticmethod
    def decide(db, payload) -> list[dict]:
        out: list[dict] = []

        for flag_key in payload.flag_keys:
            flag = FlagsRepo.get_by_key(db, flag_key)
            if flag is None:
                decision = Decision(
                    subject_id=payload.subject_id,
                    flag_key=flag_key,
                    experiment_id=None,
                    variant_key=None,
                    value_json=None,
                    source=DecisionSource.DEFAULT,
                    reason="flag_not_found",
                )
                DecisionsRepo.create(db, decision)
                out.append(
                    {
                        "flag_key": flag_key,
                        "value": None,
                        "decision_id": decision.id,
                        "source": DecisionSource.DEFAULT,
                        "reason": "flag_not_found",
                        "experiment_id": None,
                        "variant_key": None,
                    }
                )
                continue

            experiment = ExperimentsRepo.get_running_for_flag(db, flag.id)
            if experiment is None:
                out.append(
                    DecideService._persist_default(
                        db,
                        subject_id=payload.subject_id,
                        flag_key=flag_key,
                        value=flag.default_value,
                        reason="no_active_experiment",
                    )
                )
                continue

            sticky = DecisionsRepo.latest_for_subject_experiment_flag(
                db,
                subject_id=payload.subject_id,
                experiment_id=experiment.id,
                flag_key=flag_key,
            )
            if sticky and sticky.source == DecisionSource.EXPERIMENT:
                decision = Decision(
                    subject_id=payload.subject_id,
                    flag_key=flag_key,
                    experiment_id=experiment.id,
                    variant_key=sticky.variant_key,
                    value_json=sticky.value_json,
                    source=DecisionSource.EXPERIMENT,
                    reason="sticky",
                )
                DecisionsRepo.create(db, decision)
                out.append(
                    {
                        "flag_key": flag_key,
                        "value": sticky.value_json,
                        "decision_id": decision.id,
                        "source": DecisionSource.EXPERIMENT,
                        "reason": "sticky",
                        "experiment_id": experiment.id,
                        "variant_key": sticky.variant_key,
                    }
                )
                continue

            if not TargetingService.applies(experiment.targeting_rule_json, payload.attributes):
                out.append(
                    DecideService._persist_default(
                        db,
                        subject_id=payload.subject_id,
                        flag_key=flag_key,
                        value=flag.default_value,
                        reason="targeting_miss",
                    )
                )
                continue

            if not UserProtectionService.allow_subject(
                db,
                subject_id=payload.subject_id,
                current_experiment_id=experiment.id,
            ):
                out.append(
                    DecideService._persist_default(
                        db,
                        subject_id=payload.subject_id,
                        flag_key=flag_key,
                        value=flag.default_value,
                        reason="user_protection",
                    )
                )
                continue

            if not BucketingService.in_experiment_traffic(
                payload.subject_id,
                experiment.id,
                experiment.traffic_allocation_pct,
            ):
                out.append(
                    DecideService._persist_default(
                        db,
                        subject_id=payload.subject_id,
                        flag_key=flag_key,
                        value=flag.default_value,
                        reason="traffic_miss",
                    )
                )
                continue

            variant = BucketingService.pick_variant(
                payload.subject_id,
                experiment.id,
                experiment.variants_json,
                experiment.traffic_allocation_pct,
            )
            if variant is None:
                out.append(
                    DecideService._persist_default(
                        db,
                        subject_id=payload.subject_id,
                        flag_key=flag_key,
                        value=flag.default_value,
                        reason="variant_unavailable",
                    )
                )
                continue

            decision = Decision(
                subject_id=payload.subject_id,
                flag_key=flag_key,
                experiment_id=experiment.id,
                variant_key=variant["key"],
                value_json=variant["value"],
                source=DecisionSource.EXPERIMENT,
                reason="variant_assigned",
            )
            DecisionsRepo.create(db, decision)
            out.append(
                {
                    "flag_key": flag_key,
                    "value": variant["value"],
                    "decision_id": decision.id,
                    "source": DecisionSource.EXPERIMENT,
                    "reason": "variant_assigned",
                    "experiment_id": experiment.id,
                    "variant_key": variant["key"],
                }
            )

        return out

    @staticmethod
    def _persist_default(db, *, subject_id: str, flag_key: str, value: object, reason: str) -> dict:
        decision = Decision(
            subject_id=subject_id,
            flag_key=flag_key,
            experiment_id=None,
            variant_key=None,
            value_json=value,
            source=DecisionSource.DEFAULT,
            reason=reason,
        )
        DecisionsRepo.create(db, decision)
        return {
            "flag_key": flag_key,
            "value": value,
            "decision_id": decision.id,
            "source": DecisionSource.DEFAULT,
            "reason": reason,
            "experiment_id": None,
            "variant_key": None,
        }
