from __future__ import annotations

from datetime import datetime

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.decision import Decision


class DecisionsRepo:
    @staticmethod
    def get(db: Session, decision_id: str) -> Decision | None:
        return db.get(Decision, decision_id)

    @staticmethod
    def create(db: Session, decision: Decision) -> Decision:
        db.add(decision)
        db.flush()
        return decision

    @staticmethod
    def latest_for_subject_experiment(
        db: Session,
        *,
        subject_id: str,
        experiment_id: str,
    ) -> Decision | None:
        stmt = (
            select(Decision)
            .where(Decision.subject_id == subject_id, Decision.experiment_id == experiment_id)
            .order_by(desc(Decision.decided_at))
            .limit(1)
        )
        return db.scalar(stmt)

    @staticmethod
    def latest_for_subject_experiment_flag(
        db: Session,
        *,
        subject_id: str,
        experiment_id: str,
        flag_key: str,
    ) -> Decision | None:
        stmt = (
            select(Decision)
            .where(
                Decision.subject_id == subject_id,
                Decision.experiment_id == experiment_id,
                Decision.flag_key == flag_key,
            )
            .order_by(desc(Decision.decided_at))
            .limit(1)
        )
        return db.scalar(stmt)

    @staticmethod
    def list_recent_subject_decisions(
        db: Session,
        *,
        subject_id: str,
        since: datetime,
    ) -> list[Decision]:
        stmt = select(Decision).where(
            Decision.subject_id == subject_id, Decision.decided_at >= since
        )
        return list(db.scalars(stmt))
