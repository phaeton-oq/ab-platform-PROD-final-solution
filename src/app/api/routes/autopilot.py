from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.repositories.autopilot_repo import AutopilotRepo
from app.schemas.autopilot import (
    AutopilotDecisionLogListResponse,
    AutopilotDecisionLogResponse,
    AutopilotOverrideStepRequest,
    AutopilotPlanResponse,
    AutopilotPlanUpsertRequest,
)
from app.services.autopilot_service import AutopilotService

router = APIRouter(tags=["autopilot"])


def _to_plan_response(row) -> AutopilotPlanResponse:
    return AutopilotPlanResponse(
        id=row.id,
        experiment_id=row.experiment_id,
        mode=row.mode,
        is_enabled=row.is_enabled,
        steps_json=row.steps_json,
        current_step_index=row.current_step_index,
        min_step_minutes=row.min_step_minutes,
        min_exposures_total=row.min_exposures_total,
        min_exposures_per_variant=row.min_exposures_per_variant,
        max_error_rate=row.max_error_rate,
        max_latency_avg=row.max_latency_avg,
        safety_action=row.safety_action,
        last_evaluated_at=row.last_evaluated_at,
        last_transition_at=row.last_transition_at,
    )


@router.post(
    "/api/v1/experiments/{experiment_id}/autopilot/plan", response_model=AutopilotPlanResponse
)
def upsert_plan(
    experiment_id: str,
    payload: AutopilotPlanUpsertRequest,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = AutopilotService.upsert_plan(
        db, experiment_id=experiment_id, actor=actor, payload=payload
    )
    db.commit()
    return _to_plan_response(row)


@router.get(
    "/api/v1/experiments/{experiment_id}/autopilot/plan", response_model=AutopilotPlanResponse
)
def get_plan(
    experiment_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    row = AutopilotService.get_plan(db, experiment_id=experiment_id)
    return _to_plan_response(row)


@router.post(
    "/api/v1/experiments/{experiment_id}/autopilot/start", response_model=AutopilotPlanResponse
)
def start_autopilot(
    experiment_id: str,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = AutopilotService.start(db, experiment_id=experiment_id, actor=actor)
    db.commit()
    return _to_plan_response(row)


@router.post(
    "/api/v1/experiments/{experiment_id}/autopilot/stop", response_model=AutopilotPlanResponse
)
def stop_autopilot(
    experiment_id: str,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = AutopilotService.stop(db, experiment_id=experiment_id, actor=actor)
    db.commit()
    return _to_plan_response(row)


@router.post(
    "/api/v1/experiments/{experiment_id}/autopilot/override-step",
    response_model=AutopilotPlanResponse,
)
def override_step(
    experiment_id: str,
    payload: AutopilotOverrideStepRequest,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = AutopilotService.override_step(
        db,
        experiment_id=experiment_id,
        actor=actor,
        target_step_index=payload.target_step_index,
        reason=payload.reason,
    )
    db.commit()
    return _to_plan_response(row)


@router.get(
    "/api/v1/experiments/{experiment_id}/autopilot/history",
    response_model=AutopilotDecisionLogListResponse,
)
def history(
    experiment_id: str,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = AutopilotRepo.list_logs_for_experiment(
        db, experiment_id=experiment_id, limit=limit, offset=offset
    )
    return AutopilotDecisionLogListResponse(
        items=[
            AutopilotDecisionLogResponse(
                id=row.id,
                plan_id=row.plan_id,
                experiment_id=row.experiment_id,
                decision_type=row.decision_type,
                from_step=row.from_step,
                to_step=row.to_step,
                reason=row.reason,
                metrics_json=row.metrics_json,
                created_by=row.created_by,
                created_at=row.created_at,
            )
            for row in rows
        ]
    )
