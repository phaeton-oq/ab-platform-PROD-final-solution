from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.repositories.experiments_repo import ExperimentsRepo
from app.schemas.experiments import (
    ExperimentCompleteRequest,
    ExperimentCreate,
    ExperimentListResponse,
    ExperimentResponse,
    ExperimentReviewRequest,
    ExperimentUpdate,
)
from app.services.experiments_service import ExperimentsService

router = APIRouter(prefix="/api/v1/experiments", tags=["experiments"])


def _to_response(row) -> ExperimentResponse:
    return ExperimentResponse(
        id=row.id,
        flag_id=row.flag_id,
        owner_id=row.owner_id,
        name=row.name,
        status=row.status,
        traffic_allocation_pct=row.traffic_allocation_pct,
        targeting_rule_json=row.targeting_rule_json,
        variants_json=row.variants_json,
        metric_keys_json=row.metric_keys_json,
        outcome=row.outcome,
        outcome_comment=row.outcome_comment,
    )


@router.post("", response_model=ExperimentResponse)
def create_experiment(
    payload: ExperimentCreate,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.create_experiment(db, actor, payload)
    db.commit()
    return _to_response(row)


@router.get("", response_model=ExperimentListResponse)
def list_experiments(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = ExperimentsRepo.list(db, limit=limit, offset=offset)
    return ExperimentListResponse(items=[_to_response(row) for row in rows])


@router.get("/{experiment_id}", response_model=ExperimentResponse)
def get_experiment(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    from app.core.errors import NotFoundError

    row = ExperimentsRepo.get(db, experiment_id)
    if row is None:
        raise NotFoundError("experiment not found")
    return _to_response(row)


@router.patch("/{experiment_id}", response_model=ExperimentResponse)
def patch_experiment(
    experiment_id: str,
    payload: ExperimentUpdate,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.update_experiment(db, actor, experiment_id, payload)
    db.commit()
    return _to_response(row)


@router.post("/{experiment_id}/submit-review", response_model=ExperimentResponse)
def submit_review(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.submit_review(db, experiment_id)
    db.commit()
    return _to_response(row)


@router.post("/{experiment_id}/review", response_model=ExperimentResponse)
def review_experiment(
    experiment_id: str,
    payload: ExperimentReviewRequest,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.APPROVER)),
):
    row = ExperimentsService.apply_review(
        db,
        experiment_id=experiment_id,
        actor=actor,
        decision=payload.decision,
        comment=payload.comment,
    )
    db.commit()
    return _to_response(row)


@router.post("/{experiment_id}/start", response_model=ExperimentResponse)
def start_experiment(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.start_experiment(db, experiment_id)
    db.commit()
    return _to_response(row)


@router.post("/{experiment_id}/pause", response_model=ExperimentResponse)
def pause_experiment(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.pause_experiment(db, experiment_id)
    db.commit()
    return _to_response(row)


@router.post("/{experiment_id}/resume", response_model=ExperimentResponse)
def resume_experiment(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.resume_experiment(db, experiment_id)
    db.commit()
    return _to_response(row)


@router.post("/{experiment_id}/complete", response_model=ExperimentResponse)
def complete_experiment(
    experiment_id: str,
    payload: ExperimentCompleteRequest,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.complete_experiment(
        db,
        experiment_id=experiment_id,
        outcome=payload.outcome,
        comment=payload.comment,
    )
    db.commit()
    return _to_response(row)


@router.post("/{experiment_id}/archive", response_model=ExperimentResponse)
def archive_experiment(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.archive_experiment(db, experiment_id)
    db.commit()
    return _to_response(row)


@router.post("/{experiment_id}/reopen", response_model=ExperimentResponse)
def reopen_experiment(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = ExperimentsService.reopen_experiment(db, experiment_id)
    db.commit()
    return _to_response(row)
