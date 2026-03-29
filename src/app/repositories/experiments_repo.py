from __future__ import annotations

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models.base import ExperimentStatus, ReviewDecision
from app.models.experiment import Experiment
from app.models.experiment_review import ExperimentReview
from app.models.experiment_version import ExperimentVersion


class ExperimentsRepo:
    @staticmethod
    def get(db: Session, experiment_id: str) -> Experiment | None:
        return db.get(Experiment, experiment_id)

    @staticmethod
    def list(db: Session, *, limit: int | None = None, offset: int = 0) -> list[Experiment]:
        stmt = select(Experiment).order_by(Experiment.created_at.desc()).offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(db.scalars(stmt))

    @staticmethod
    def create(db: Session, experiment: Experiment) -> Experiment:
        db.add(experiment)
        db.flush()
        return experiment

    @staticmethod
    def save_version(db: Session, version: ExperimentVersion) -> ExperimentVersion:
        db.add(version)
        db.flush()
        return version

    @staticmethod
    def add_review(db: Session, review: ExperimentReview) -> ExperimentReview:
        db.add(review)
        db.flush()
        return review

    @staticmethod
    def get_review_for_round(
        db: Session,
        *,
        experiment_id: str,
        reviewer_id: str,
        review_round: int,
    ) -> ExperimentReview | None:
        stmt = select(ExperimentReview).where(
            ExperimentReview.experiment_id == experiment_id,
            ExperimentReview.reviewer_id == reviewer_id,
            ExperimentReview.review_round == review_round,
        )
        return db.scalar(stmt)

    @staticmethod
    def list_reviews(
        db: Session,
        experiment_id: str,
        review_round: int | None = None,
    ) -> list[ExperimentReview]:
        stmt = select(ExperimentReview).where(ExperimentReview.experiment_id == experiment_id)
        if review_round is not None:
            stmt = stmt.where(ExperimentReview.review_round == review_round)
        return list(db.scalars(stmt))

    @staticmethod
    def count_approvals(db: Session, experiment_id: str) -> int:
        stmt = select(ExperimentReview).where(
            ExperimentReview.experiment_id == experiment_id,
            ExperimentReview.decision == ReviewDecision.APPROVE,
        )
        return len(list(db.scalars(stmt)))

    @staticmethod
    def get_running_for_flag(db: Session, flag_id: str) -> Experiment | None:
        stmt = select(Experiment).where(
            Experiment.flag_id == flag_id,
            Experiment.status == ExperimentStatus.RUNNING,
        )
        return db.scalar(stmt)

    @staticmethod
    def has_active_or_paused_conflict(
        db: Session, flag_id: str, exclude_id: str | None = None
    ) -> bool:
        stmt = select(Experiment).where(
            Experiment.flag_id == flag_id,
            Experiment.status.in_([ExperimentStatus.RUNNING, ExperimentStatus.PAUSED]),
        )
        if exclude_id:
            stmt = stmt.where(Experiment.id != exclude_id)
        return db.scalar(stmt) is not None

    @staticmethod
    def list_running(db: Session) -> list[Experiment]:
        stmt = select(Experiment).where(Experiment.status == ExperimentStatus.RUNNING)
        return list(db.scalars(stmt))

    @staticmethod
    def find_by_flag_and_statuses(
        db: Session,
        *,
        flag_id: str,
        statuses: list[ExperimentStatus],
    ) -> list[Experiment]:
        stmt = select(Experiment).where(
            and_(Experiment.flag_id == flag_id, Experiment.status.in_(statuses))
        )
        return list(db.scalars(stmt))
