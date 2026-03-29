from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.models.event_type import EventType
from app.repositories.event_catalog_repo import EventCatalogRepo
from app.schemas.event_catalog import EventTypeCreate, EventTypeResponse, EventTypeUpdate

router = APIRouter(prefix="/api/v1/event-catalog", tags=["event_catalog"])


def _to_response(row: EventType) -> EventTypeResponse:
    return EventTypeResponse(
        key=row.key,
        name=row.name,
        description=row.description,
        required_props_json=row.required_props_json,
        requires_exposure=row.requires_exposure,
        is_archived=row.is_archived,
    )


@router.post("", response_model=EventTypeResponse)
def create_event_type(
    payload: EventTypeCreate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = EventType(
        key=payload.key,
        name=payload.name,
        description=payload.description,
        required_props_json=payload.required_props_json,
        requires_exposure=payload.requires_exposure,
    )
    EventCatalogRepo.create(db, row)
    db.commit()
    return _to_response(row)


@router.get("", response_model=list[EventTypeResponse])
def list_event_types(
    db=Depends(get_db_dep), _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.VIEWER))
):
    return [_to_response(row) for row in EventCatalogRepo.list(db)]


@router.patch("/{event_key}", response_model=EventTypeResponse)
def patch_event_type(
    event_key: str,
    payload: EventTypeUpdate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    from app.core.errors import NotFoundError

    row = EventCatalogRepo.get_by_key(db, event_key)
    if row is None:
        raise NotFoundError("event type not found")

    if payload.name is not None:
        row.name = payload.name
    if payload.description is not None:
        row.description = payload.description
    if payload.required_props_json is not None:
        row.required_props_json = payload.required_props_json
    if payload.requires_exposure is not None:
        row.requires_exposure = payload.requires_exposure
    if payload.is_archived is not None:
        row.is_archived = payload.is_archived

    db.commit()
    return _to_response(row)
