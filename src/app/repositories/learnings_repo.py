from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.learning import Learning, LearningRevision


class LearningsRepo:
    @staticmethod
    def create(db: Session, row: Learning) -> Learning:
        db.add(row)
        db.flush()
        return row

    @staticmethod
    def get(db: Session, learning_id: str) -> Learning | None:
        return db.get(Learning, learning_id)

    @staticmethod
    def get_by_experiment(db: Session, experiment_id: str) -> Learning | None:
        stmt = select(Learning).where(Learning.experiment_id == experiment_id)
        return db.scalar(stmt)

    @staticmethod
    def list_all(db: Session) -> list[Learning]:
        stmt = select(Learning).order_by(desc(Learning.created_at))
        return list(db.scalars(stmt))

    @staticmethod
    def create_revision(db: Session, row: LearningRevision) -> LearningRevision:
        db.add(row)
        db.flush()
        return row

    @staticmethod
    def list_revisions(db: Session, learning_id: str) -> list[LearningRevision]:
        stmt = (
            select(LearningRevision)
            .where(LearningRevision.learning_id == learning_id)
            .order_by(desc(LearningRevision.revision))
        )
        return list(db.scalars(stmt))
