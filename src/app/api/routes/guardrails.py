from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.repositories.guardrails_repo import GuardrailsRepo
from app.schemas.guardrails import (
    GuardrailRuleCreate,
    GuardrailRuleResponse,
    GuardrailRuleUpdate,
    GuardrailTriggerResponse,
)
from app.services.guardrails_service import GuardrailsService

router = APIRouter(tags=["guardrails"])


def _rule_to_response(row) -> GuardrailRuleResponse:
    return GuardrailRuleResponse(
        id=row.id,
        experiment_id=row.experiment_id,
        metric_key=row.metric_key,
        threshold=row.threshold,
        window_minutes=row.window_minutes,
        action=row.action,
        is_active=row.is_active,
    )


def _trigger_to_response(row) -> GuardrailTriggerResponse:
    return GuardrailTriggerResponse(
        id=row.id,
        experiment_id=row.experiment_id,
        metric_key=row.metric_key,
        threshold=row.threshold,
        window_minutes=row.window_minutes,
        action=row.action,
        actual_value=row.actual_value,
        triggered_at=row.triggered_at,
    )


@router.post("/api/v1/experiments/{experiment_id}/guardrails", response_model=GuardrailRuleResponse)
def create_guardrail(
    experiment_id: str,
    payload: GuardrailRuleCreate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = GuardrailsService.create_rule(db, experiment_id=experiment_id, payload=payload)
    db.commit()
    return _rule_to_response(row)


@router.get(
    "/api/v1/experiments/{experiment_id}/guardrails", response_model=list[GuardrailRuleResponse]
)
def list_guardrails(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = GuardrailsRepo.list_rules_for_experiment(db, experiment_id)
    return [_rule_to_response(row) for row in rows]


@router.patch(
    "/api/v1/experiments/{experiment_id}/guardrails/{rule_id}", response_model=GuardrailRuleResponse
)
def patch_guardrail(
    experiment_id: str,
    rule_id: str,
    payload: GuardrailRuleUpdate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    from app.core.errors import NotFoundError

    row = GuardrailsRepo.get_rule(db, rule_id)
    if row is None or row.experiment_id != experiment_id:
        raise NotFoundError("guardrail rule not found")

    if payload.threshold is not None:
        row.threshold = payload.threshold
    if payload.window_minutes is not None:
        row.window_minutes = payload.window_minutes
    if payload.action is not None:
        row.action = payload.action
    if payload.is_active is not None:
        row.is_active = payload.is_active

    db.commit()
    return _rule_to_response(row)


@router.get("/api/v1/guardrails/triggers", response_model=list[GuardrailTriggerResponse])
def list_guardrail_triggers(
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = GuardrailsRepo.list_triggers(db)
    return [_trigger_to_response(row) for row in rows]
