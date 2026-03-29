from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.services.attribution_service import AttributionService
from app.services.autopilot_service import AutopilotService
from app.services.guardrails_service import GuardrailsService

router = APIRouter(prefix="/api/v1/admin/jobs", tags=["admin"])


@router.post("/run")
def run_admin_jobs(
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN)),
):
    pending_result = AttributionService.reconcile_pending(db)
    guardrails_result = GuardrailsService.evaluate_all(db)
    autopilot_result = AutopilotService.evaluate_all(db)
    db.commit()

    return {
        "pending": {
            "reconciled": int(pending_result.get("accepted_from_pending", 0)),
            "expired": int(pending_result.get("expired", 0)),
        },
        "guardrails_fired": len(guardrails_result),
        "autopilot_decisions": len(autopilot_result),
    }
