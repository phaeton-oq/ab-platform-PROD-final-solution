from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.schemas.events import EventBatchRequest, EventBatchResponse
from app.services.event_ingest_service import EventIngestService

router = APIRouter(prefix="/api/v1/events", tags=["events"])


@router.post("/batch", response_model=EventBatchResponse)
def ingest_events(
    payload: EventBatchRequest,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.VIEWER)),
):
    result = EventIngestService.ingest_batch(db, payload)
    db.commit()
    return EventBatchResponse(**result)
