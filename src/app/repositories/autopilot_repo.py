from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.autopilot import AutopilotDecisionLog, AutopilotPlan
from app.models.base import AutopilotMode


class AutopilotRepo:
    @staticmethod
    def get_plan(db: Session, plan_id: str) -> AutopilotPlan | None:
        return db.get(AutopilotPlan, plan_id)

    @staticmethod
    def get_plan_by_experiment(db: Session, experiment_id: str) -> AutopilotPlan | None:
        stmt = select(AutopilotPlan).where(AutopilotPlan.experiment_id == experiment_id)
        return db.scalar(stmt)

    @staticmethod
    def save_plan(db: Session, row: AutopilotPlan) -> AutopilotPlan:
        db.add(row)
        db.flush()
        return row

    @staticmethod
    def list_enabled_auto_plans(db: Session) -> list[AutopilotPlan]:
        stmt = select(AutopilotPlan).where(
            AutopilotPlan.is_enabled.is_(True), AutopilotPlan.mode == AutopilotMode.AUTO
        )
        return list(db.scalars(stmt))

    @staticmethod
    def add_log(db: Session, row: AutopilotDecisionLog) -> AutopilotDecisionLog:
        db.add(row)
        db.flush()
        return row

    @staticmethod
    def list_logs_for_experiment(
        db: Session, *, experiment_id: str, limit: int, offset: int
    ) -> list[AutopilotDecisionLog]:
        stmt = (
            select(AutopilotDecisionLog)
            .where(AutopilotDecisionLog.experiment_id == experiment_id)
            .order_by(desc(AutopilotDecisionLog.id))
            .offset(offset)
            .limit(limit)
        )
        return list(db.scalars(stmt))
