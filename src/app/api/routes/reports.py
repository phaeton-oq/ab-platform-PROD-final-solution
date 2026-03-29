from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.schemas.reports import ExperimentReportResponse, VariantMetrics
from app.services.reports_service import ReportsService

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.get("/experiments/{experiment_id}", response_model=ExperimentReportResponse)
def experiment_report(
    experiment_id: str,
    from_dt: datetime = Query(alias="from"),
    to_dt: datetime = Query(alias="to"),
    granularity: str = Query(default="hour"),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    report = ReportsService.build_experiment_report(
        db,
        experiment_id=experiment_id,
        from_dt=from_dt,
        to_dt=to_dt,
        granularity=granularity,
    )
    return ExperimentReportResponse(
        experiment_id=report["experiment_id"],
        from_dt=report["from"],
        to_dt=report["to"],
        granularity=report["granularity"],
        variants=[VariantMetrics(**item) for item in report["variants"]],
        outcome=report["outcome"],
        outcome_comment=report["outcome_comment"],
    )
