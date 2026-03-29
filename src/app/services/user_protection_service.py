from __future__ import annotations

from datetime import timedelta

from app.core.config import get_settings
from app.models.base import DecisionSource
from app.repositories.decisions_repo import DecisionsRepo
from app.utils.time import now_utc


class UserProtectionService:
    @staticmethod
    def allow_subject(db, *, subject_id: str, current_experiment_id: str) -> bool:
        settings = get_settings()
        since = now_utc() - timedelta(days=settings.user_cooldown_days)
        decisions = DecisionsRepo.list_recent_subject_decisions(
            db, subject_id=subject_id, since=since
        )

        experiment_ids = {
            row.experiment_id
            for row in decisions
            if row.experiment_id
            and row.experiment_id != current_experiment_id
            and row.source == DecisionSource.EXPERIMENT
        }
        return len(experiment_ids) < settings.max_active_experiments_per_subject
