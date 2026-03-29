from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.models.metric import Metric
from app.repositories.metric_catalog_repo import MetricCatalogRepo
from app.schemas.metric_catalog import MetricCreate, MetricResponse, MetricUpdate

router = APIRouter(prefix="/api/v1/metric-catalog", tags=["metric_catalog"])


def _to_response(row: Metric) -> MetricResponse:
    return MetricResponse(
        key=row.key,
        name=row.name,
        description=row.description,
        formula_json=row.formula_json,
        requires_exposure=row.requires_exposure,
        is_guardrail=row.is_guardrail,
        is_archived=row.is_archived,
    )


@router.post("", response_model=MetricResponse)
def create_metric(
    payload: MetricCreate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = Metric(
        key=payload.key,
        name=payload.name,
        description=payload.description,
        formula_json=payload.formula_json,
        requires_exposure=payload.requires_exposure,
        is_guardrail=payload.is_guardrail,
    )
    MetricCatalogRepo.create(db, row)
    db.commit()
    return _to_response(row)


@router.get("", response_model=list[MetricResponse])
def list_metrics(
    db=Depends(get_db_dep), _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.VIEWER))
):
    return [_to_response(row) for row in MetricCatalogRepo.list(db)]


@router.patch("/{metric_key}", response_model=MetricResponse)
def patch_metric(
    metric_key: str,
    payload: MetricUpdate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    from app.core.errors import NotFoundError

    row = MetricCatalogRepo.get_by_key(db, metric_key)
    if row is None:
        raise NotFoundError("metric not found")

    if payload.name is not None:
        row.name = payload.name
    if payload.description is not None:
        row.description = payload.description
    if payload.formula_json is not None:
        row.formula_json = payload.formula_json
    if payload.requires_exposure is not None:
        row.requires_exposure = payload.requires_exposure
    if payload.is_guardrail is not None:
        row.is_guardrail = payload.is_guardrail
    if payload.is_archived is not None:
        row.is_archived = payload.is_archived

    db.commit()
    return _to_response(row)
