from __future__ import annotations

from app.core.errors import ConflictError, NotFoundError
from app.models.base import ExperimentStatus
from app.models.feature_flag import FeatureFlag
from app.models.learning import Learning, LearningRevision
from app.repositories.experiments_repo import ExperimentsRepo
from app.repositories.learnings_repo import LearningsRepo


class LearningsService:
    @staticmethod
    def _snapshot(row: Learning) -> dict:
        return {
            "id": row.id,
            "experiment_id": row.experiment_id,
            "flag_key": row.flag_key,
            "owner_id": row.owner_id,
            "title": row.title,
            "hypothesis": row.hypothesis,
            "primary_metric_key": row.primary_metric_key,
            "guardrail_keys_json": row.guardrail_keys_json,
            "outcome": row.outcome,
            "action": row.action,
            "summary": row.summary,
            "tags_json": row.tags_json,
            "context_json": row.context_json,
            "report_url": row.report_url,
            "ticket_url": row.ticket_url,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }

    @staticmethod
    def _create_revision(db, *, row: Learning, editor_id: str | None) -> None:
        current = LearningsRepo.list_revisions(db, row.id)
        next_revision = 1 if not current else (current[0].revision + 1)
        LearningsRepo.create_revision(
            db,
            LearningRevision(
                learning_id=row.id,
                revision=next_revision,
                editor_id=editor_id,
                snapshot_json=LearningsService._snapshot(row),
            ),
        )

    @staticmethod
    def create_learning(db, *, actor, payload) -> Learning:
        if LearningsRepo.get_by_experiment(db, payload.experiment_id) is not None:
            raise ConflictError("learning for experiment already exists")

        experiment = ExperimentsRepo.get(db, payload.experiment_id)
        if experiment is None:
            raise NotFoundError("experiment not found")
        if experiment.status not in {ExperimentStatus.COMPLETED, ExperimentStatus.ARCHIVED}:
            raise ConflictError("learning can be created only for completed/archived experiment")

        flag = db.get(FeatureFlag, experiment.flag_id)
        if flag is None:
            raise NotFoundError("flag not found for experiment")

        row = Learning(
            experiment_id=payload.experiment_id,
            flag_key=flag.key,
            owner_id=experiment.owner_id,
            title=payload.title,
            hypothesis=payload.hypothesis,
            primary_metric_key=payload.primary_metric_key,
            guardrail_keys_json=payload.guardrail_keys,
            outcome=payload.outcome,
            action=payload.action,
            summary=payload.summary,
            tags_json=payload.tags,
            context_json=payload.context_json,
            report_url=payload.report_url,
            ticket_url=payload.ticket_url,
            created_by=actor.id,
            updated_by=actor.id,
        )
        LearningsRepo.create(db, row)
        LearningsService._create_revision(db, row=row, editor_id=actor.id)
        return row

    @staticmethod
    def update_learning(db, *, actor, learning_id: str, payload) -> Learning:
        row = LearningsRepo.get(db, learning_id)
        if row is None:
            raise NotFoundError("learning not found")

        if payload.title is not None:
            row.title = payload.title
        if payload.hypothesis is not None:
            row.hypothesis = payload.hypothesis
        if payload.primary_metric_key is not None:
            row.primary_metric_key = payload.primary_metric_key
        if payload.guardrail_keys is not None:
            row.guardrail_keys_json = payload.guardrail_keys
        if payload.outcome is not None:
            row.outcome = payload.outcome
        if payload.action is not None:
            row.action = payload.action
        if payload.summary is not None:
            row.summary = payload.summary
        if payload.tags is not None:
            row.tags_json = payload.tags
        if payload.context_json is not None:
            row.context_json = payload.context_json
        if payload.report_url is not None:
            row.report_url = payload.report_url
        if payload.ticket_url is not None:
            row.ticket_url = payload.ticket_url

        row.updated_by = actor.id
        db.flush()
        LearningsService._create_revision(db, row=row, editor_id=actor.id)
        return row

    @staticmethod
    def list_learnings(
        db,
        *,
        q: str | None,
        flag_key: str | None,
        owner_id: str | None,
        outcome,
        tag: str | None,
        limit: int,
        offset: int,
    ) -> list[Learning]:
        rows = LearningsRepo.list_all(db)
        q_norm = (q or "").strip().lower()

        out: list[Learning] = []
        for row in rows:
            if flag_key and row.flag_key != flag_key:
                continue
            if owner_id and row.owner_id != owner_id:
                continue
            if outcome and row.outcome != outcome:
                continue
            if tag and tag not in row.tags_json:
                continue
            if q_norm:
                blob = " ".join(
                    [
                        row.title,
                        row.hypothesis,
                        row.summary,
                        " ".join(row.tags_json),
                    ]
                ).lower()
                if q_norm not in blob:
                    continue
            out.append(row)

        return out[offset : offset + limit]

    @staticmethod
    def find_similar(db, *, experiment_id: str, limit: int) -> list[dict]:
        experiment = ExperimentsRepo.get(db, experiment_id)
        if experiment is None:
            raise NotFoundError("experiment not found")

        base_flag = db.get(FeatureFlag, experiment.flag_id)
        if base_flag is None:
            raise NotFoundError("flag not found for experiment")

        base_metrics = set(experiment.metric_keys_json or [])
        base_learning = LearningsRepo.get_by_experiment(db, experiment_id)
        base_tags = set(base_learning.tags_json if base_learning else [])
        base_outcome = base_learning.outcome if base_learning else None

        candidates = [
            row for row in LearningsRepo.list_all(db) if row.experiment_id != experiment_id
        ]

        scored: list[dict] = []
        for row in candidates:
            score = 0
            if row.flag_key == base_flag.key:
                score += 5

            candidate_exp = ExperimentsRepo.get(db, row.experiment_id)
            candidate_metrics = (
                set(candidate_exp.metric_keys_json or []) if candidate_exp else set()
            )
            if base_metrics.intersection(candidate_metrics):
                score += 2

            if base_tags and base_tags.intersection(set(row.tags_json)):
                score += 1

            if base_outcome is not None and row.outcome == base_outcome:
                score += 1

            scored.append(
                {
                    "learning_id": row.id,
                    "experiment_id": row.experiment_id,
                    "title": row.title,
                    "outcome": row.outcome,
                    "score": score,
                    "summary": row.summary,
                    "created_at": row.created_at,
                }
            )

        scored.sort(key=lambda item: (item["score"], item["created_at"]), reverse=True)
        return scored[:limit]

    @staticmethod
    def ensure_learning_exists(db, *, experiment_id: str) -> None:
        if LearningsRepo.get_by_experiment(db, experiment_id) is None:
            raise ConflictError("learning is required before archive")
