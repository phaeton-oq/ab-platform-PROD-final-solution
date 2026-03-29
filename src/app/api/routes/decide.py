from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.observability.metrics import DECIDE_REQUESTS_TOTAL
from app.schemas.decide import DecideRequest, DecideResponse
from app.services.decide_service import DecideService

router = APIRouter(prefix="/api/v1/decide", tags=["decide"])


@router.post("", response_model=DecideResponse)
def decide(
    payload: DecideRequest,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.VIEWER)),
):
    DECIDE_REQUESTS_TOTAL.inc()
    decisions = DecideService.decide(db, payload)
    db.commit()
    return DecideResponse(decisions=decisions)
