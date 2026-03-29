from __future__ import annotations

from app.core.config import get_settings
from app.core.errors import ConflictError, NotFoundError, ValidationFailure
from app.models.base import (
    ExperimentOutcome,
    ExperimentStatus,
    NotificationEventType,
    NotificationSeverity,
    ReviewDecision,
)
from app.models.experiment import ALLOWED_TRANSITIONS, Experiment, mark_completed, mark_started
from app.models.experiment_review import ExperimentReview
from app.models.experiment_version import ExperimentVersion
from app.repositories.experiments_repo import ExperimentsRepo
from app.repositories.flags_repo import FlagsRepo
from app.services.learnings_service import LearningsService
from app.services.notifications_service import NotificationsService
from app.services.review_service import ReviewService


class ExperimentsService:
    @staticmethod
    def _validate_variants(traffic_allocation_pct: int, variants: list[dict]) -> None:
        if not variants:
            raise ValidationFailure("at least one variant is required")

        control_count = sum(1 for item in variants if bool(item.get("is_control")))
        if control_count != 1:
            raise ValidationFailure("exactly one control variant is required")

        total_weight = sum(int(item.get("weight_pct", 0)) for item in variants)
        if total_weight != traffic_allocation_pct:
            raise ValidationFailure(
                "sum of variant weights must equal traffic_allocation_pct",
                details={
                    "sum_weights": total_weight,
                    "traffic_allocation_pct": traffic_allocation_pct,
                },
            )

    @staticmethod
    def _snapshot(experiment: Experiment) -> dict:
        return {
            "name": experiment.name,
            "status": experiment.status,
            "traffic_allocation_pct": experiment.traffic_allocation_pct,
            "targeting_rule_json": experiment.targeting_rule_json,
            "variants_json": experiment.variants_json,
            "metric_keys_json": experiment.metric_keys_json,
            "current_version": experiment.current_version,
        }

    @staticmethod
    def create_experiment(db, actor, payload) -> Experiment:
        flag = FlagsRepo.get_by_key(db, payload.flag_key)
        if flag is None:
            raise NotFoundError("flag not found", details={"flag_key": payload.flag_key})

        ExperimentsService._validate_variants(
            payload.traffic_allocation_pct,
            [v.model_dump() for v in payload.variants],
        )

        row = Experiment(
            flag_id=flag.id,
            owner_id=actor.id,
            name=payload.name,
            status=ExperimentStatus.DRAFT,
            traffic_allocation_pct=payload.traffic_allocation_pct,
            targeting_rule_json=payload.targeting_rule_json,
            variants_json=[item.model_dump() for item in payload.variants],
            metric_keys_json=payload.metric_keys,
            current_version=1,
        )
        ExperimentsRepo.create(db, row)

        ExperimentsRepo.save_version(
            db,
            ExperimentVersion(
                experiment_id=row.id,
                version=1,
                snapshot_json=ExperimentsService._snapshot(row),
                changed_by=actor.id,
            ),
        )
        return row

    @staticmethod
    def update_experiment(db, actor, experiment_id: str, payload) -> Experiment:
        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")

        if row.status != ExperimentStatus.DRAFT:
            raise ConflictError("only draft experiments can be edited")

        if payload.name is not None:
            row.name = payload.name
        if payload.targeting_rule_json is not None:
            row.targeting_rule_json = payload.targeting_rule_json
        if payload.metric_keys is not None:
            row.metric_keys_json = payload.metric_keys

        if payload.traffic_allocation_pct is not None:
            row.traffic_allocation_pct = payload.traffic_allocation_pct

        if payload.variants is not None:
            row.variants_json = [item.model_dump() for item in payload.variants]

        ExperimentsService._validate_variants(row.traffic_allocation_pct, row.variants_json)

        row.current_version += 1
        ExperimentsRepo.save_version(
            db,
            ExperimentVersion(
                experiment_id=row.id,
                version=row.current_version,
                snapshot_json=ExperimentsService._snapshot(row),
                changed_by=actor.id,
            ),
        )
        db.flush()
        return row

    @staticmethod
    def transition(row: Experiment, target: ExperimentStatus) -> None:
        if target not in ALLOWED_TRANSITIONS[row.status]:
            raise ConflictError(
                "invalid status transition",
                details={"current": row.status, "target": target},
            )

        row.status = target

    @staticmethod
    def submit_review(db, experiment_id: str) -> Experiment:
        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")

        ExperimentsService.transition(row, ExperimentStatus.IN_REVIEW)
        return row

    @staticmethod
    def apply_review(
        db, *, experiment_id: str, actor, decision: ReviewDecision, comment: str
    ) -> Experiment:
        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")
        if row.status != ExperimentStatus.IN_REVIEW:
            raise ConflictError("experiment is not in review")

        threshold = ReviewService.ensure_reviewer_allowed(
            db,
            owner_id=row.owner_id,
            reviewer_id=actor.id,
            reviewer_role=actor.role,
        )

        current_round = row.current_version
        review_row = ExperimentsRepo.get_review_for_round(
            db,
            experiment_id=row.id,
            reviewer_id=actor.id,
            review_round=current_round,
        )
        if review_row is None:
            review_row = ExperimentReview(
                experiment_id=row.id,
                reviewer_id=actor.id,
                decision=decision,
                comment=comment,
                review_round=current_round,
            )
            ExperimentsRepo.add_review(db, review_row)
        else:
            review_row.decision = decision
            review_row.comment = comment
            db.flush()

        if decision == ReviewDecision.REQUEST_CHANGES:
            row.status = ExperimentStatus.DRAFT
            return row

        if decision == ReviewDecision.REJECT:
            row.status = ExperimentStatus.REJECTED
            return row

        reviews = ExperimentsRepo.list_reviews(db, row.id, review_round=current_round)
        approvers = {
            item.reviewer_id for item in reviews if item.decision == ReviewDecision.APPROVE
        }
        if len(approvers) >= threshold:
            row.status = ExperimentStatus.APPROVED

        db.flush()
        return row

    @staticmethod
    def start_experiment(db, experiment_id: str) -> Experiment:
        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")
        if row.status != ExperimentStatus.APPROVED:
            raise ConflictError("only approved experiment can be started")

        if ExperimentsRepo.has_active_or_paused_conflict(db, row.flag_id, exclude_id=row.id):
            raise ConflictError("another active/paused experiment exists for the same flag")

        row.status = ExperimentStatus.RUNNING
        mark_started(row)
        NotificationsService.emit_safe(
            db,
            event_type=NotificationEventType.EXPERIMENT_STARTED,
            severity=NotificationSeverity.INFO,
            title="Experiment started",
            message=f"Experiment {row.id} is running",
            experiment_id=row.id,
            owner_id=row.owner_id,
        )
        db.flush()
        return row

    @staticmethod
    def pause_experiment(db, experiment_id: str) -> Experiment:
        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")
        ExperimentsService.transition(row, ExperimentStatus.PAUSED)
        NotificationsService.emit_safe(
            db,
            event_type=NotificationEventType.EXPERIMENT_PAUSED,
            severity=NotificationSeverity.WARNING,
            title="Experiment paused",
            message=f"Experiment {row.id} moved to paused",
            experiment_id=row.id,
            owner_id=row.owner_id,
        )
        db.flush()
        return row

    @staticmethod
    def resume_experiment(db, experiment_id: str) -> Experiment:
        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")
        if ExperimentsRepo.has_active_or_paused_conflict(db, row.flag_id, exclude_id=row.id):
            raise ConflictError("another active/paused experiment exists for the same flag")
        ExperimentsService.transition(row, ExperimentStatus.RUNNING)
        NotificationsService.emit_safe(
            db,
            event_type=NotificationEventType.EXPERIMENT_RESUMED,
            severity=NotificationSeverity.INFO,
            title="Experiment resumed",
            message=f"Experiment {row.id} moved back to running",
            experiment_id=row.id,
            owner_id=row.owner_id,
        )
        db.flush()
        return row

    @staticmethod
    def complete_experiment(
        db,
        *,
        experiment_id: str,
        outcome: ExperimentOutcome,
        comment: str,
    ) -> Experiment:
        if not comment.strip():
            raise ValidationFailure("completion comment is required")

        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")
        if row.status not in {ExperimentStatus.RUNNING, ExperimentStatus.PAUSED}:
            raise ConflictError("only running/paused experiments can be completed")

        row.status = ExperimentStatus.COMPLETED
        row.outcome = outcome
        row.outcome_comment = comment
        mark_completed(row)
        NotificationsService.emit_safe(
            db,
            event_type=NotificationEventType.EXPERIMENT_COMPLETED,
            severity=NotificationSeverity.INFO,
            title="Experiment completed",
            message=f"Experiment {row.id} completed with outcome {outcome}",
            experiment_id=row.id,
            owner_id=row.owner_id,
            metadata={"outcome": outcome, "comment": comment},
        )
        db.flush()
        return row

    @staticmethod
    def archive_experiment(db, experiment_id: str) -> Experiment:
        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")
        if get_settings().require_learning_on_archive:
            LearningsService.ensure_learning_exists(db, experiment_id=experiment_id)

        ExperimentsService.transition(row, ExperimentStatus.ARCHIVED)
        db.flush()
        return row

    @staticmethod
    def reopen_experiment(db, experiment_id: str) -> Experiment:
        row = ExperimentsRepo.get(db, experiment_id)
        if row is None:
            raise NotFoundError("experiment not found")
        if row.status != ExperimentStatus.REJECTED:
            raise ConflictError("only rejected experiments can be reopened")

        row.status = ExperimentStatus.DRAFT
        db.flush()
        return row
