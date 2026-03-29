from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db_dep, require_roles
from app.models.base import LearningOutcome, Role
from app.repositories.learnings_repo import LearningsRepo
from app.schemas.learnings import (
    LearningCreate,
    LearningListResponse,
    LearningResponse,
    LearningRevisionResponse,
    LearningUpdate,
    SimilarLearningListResponse,
    SimilarLearningResponse,
)
from app.services.learnings_service import LearningsService

router = APIRouter(prefix="/api/v1/learnings", tags=["learnings"])


def _to_response(row) -> LearningResponse:
    return LearningResponse(
        id=row.id,
        experiment_id=row.experiment_id,
        flag_key=row.flag_key,
        owner_id=row.owner_id,
        title=row.title,
        hypothesis=row.hypothesis,
        primary_metric_key=row.primary_metric_key,
        guardrail_keys_json=row.guardrail_keys_json,
        outcome=row.outcome,
        action=row.action,
        summary=row.summary,
        tags_json=row.tags_json,
        context_json=row.context_json,
        report_url=row.report_url,
        ticket_url=row.ticket_url,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.post("", response_model=LearningResponse)
def create_learning(
    payload: LearningCreate,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = LearningsService.create_learning(db, actor=actor, payload=payload)
    db.commit()
    return _to_response(row)


@router.get("", response_model=LearningListResponse)
def list_learnings(
    q: str | None = None,
    flag_key: str | None = None,
    owner_id: str | None = None,
    outcome: LearningOutcome | None = None,
    tag: str | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = LearningsService.list_learnings(
        db,
        q=q,
        flag_key=flag_key,
        owner_id=owner_id,
        outcome=outcome,
        tag=tag,
        limit=limit,
        offset=offset,
    )
    return LearningListResponse(items=[_to_response(row) for row in rows])


@router.get("/similar/{experiment_id}", response_model=SimilarLearningListResponse)
def find_similar(
    experiment_id: str,
    limit: int = Query(default=10, ge=1, le=100),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = LearningsService.find_similar(db, experiment_id=experiment_id, limit=limit)
    return SimilarLearningListResponse(items=[SimilarLearningResponse(**row) for row in rows])


@router.get("/{learning_id}", response_model=LearningResponse)
def get_learning(
    learning_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    from app.core.errors import NotFoundError

    row = LearningsRepo.get(db, learning_id)
    if row is None:
        raise NotFoundError("learning not found")
    return _to_response(row)


@router.patch("/{learning_id}", response_model=LearningResponse)
def patch_learning(
    learning_id: str,
    payload: LearningUpdate,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = LearningsService.update_learning(
        db, actor=actor, learning_id=learning_id, payload=payload
    )
    db.commit()
    return _to_response(row)


@router.get("/{learning_id}/revisions", response_model=list[LearningRevisionResponse])
def get_revisions(
    learning_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = LearningsRepo.list_revisions(db, learning_id)
    return [
        LearningRevisionResponse(
            id=row.id,
            learning_id=row.learning_id,
            revision=row.revision,
            editor_id=row.editor_id,
            snapshot_json=row.snapshot_json,
            created_at=row.created_at,
        )
        for row in rows
    ]
