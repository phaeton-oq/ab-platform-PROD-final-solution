from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.aggregates import GuardrailRule
from app.models.base import ExperimentStatus
from app.models.experiment import Experiment
from app.models.guardrail_trigger import GuardrailTrigger


class GuardrailsRepo:
    @staticmethod
    def create_rule(db: Session, rule: GuardrailRule) -> GuardrailRule:
        db.add(rule)
        db.flush()
        return rule

    @staticmethod
    def get_rule(db: Session, rule_id: str) -> GuardrailRule | None:
        return db.get(GuardrailRule, rule_id)

    @staticmethod
    def list_rules_for_experiment(db: Session, experiment_id: str) -> list[GuardrailRule]:
        stmt = select(GuardrailRule).where(GuardrailRule.experiment_id == experiment_id)
        return list(db.scalars(stmt))

    @staticmethod
    def list_active_rules_for_running_experiments(
        db: Session,
    ) -> list[tuple[GuardrailRule, Experiment]]:
        stmt = (
            select(GuardrailRule, Experiment)
            .join(Experiment, Experiment.id == GuardrailRule.experiment_id)
            .where(GuardrailRule.is_active.is_(True), Experiment.status == ExperimentStatus.RUNNING)
        )
        return list(db.execute(stmt).all())

    @staticmethod
    def add_trigger(db: Session, trigger: GuardrailTrigger) -> GuardrailTrigger:
        db.add(trigger)
        db.flush()
        return trigger

    @staticmethod
    def list_triggers(db: Session) -> list[GuardrailTrigger]:
        stmt = select(GuardrailTrigger).order_by(GuardrailTrigger.triggered_at.desc())
        return list(db.scalars(stmt))
