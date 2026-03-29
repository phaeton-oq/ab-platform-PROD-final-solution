from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.repositories.flags_repo import FlagsRepo
from app.schemas.flags import FlagCreate, FlagResponse, FlagUpdateDefault
from app.services.flags_service import FlagsService

router = APIRouter(prefix="/api/v1/flags", tags=["flags"])


@router.post("", response_model=FlagResponse)
def create_flag(
    payload: FlagCreate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = FlagsService.create_flag(db, payload)
    db.commit()
    return FlagResponse(
        key=row.key,
        value_type=row.value_type,
        default_value=row.default_value,
        description=row.description,
    )


@router.get("", response_model=list[FlagResponse])
def list_flags(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.VIEWER)),
):
    rows = FlagsRepo.list(db, limit=limit, offset=offset)
    return [
        FlagResponse(
            key=row.key,
            value_type=row.value_type,
            default_value=row.default_value,
            description=row.description,
        )
        for row in rows
    ]


@router.get("/{flag_key}", response_model=FlagResponse)
def get_flag(
    flag_key: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.VIEWER)),
):
    from app.core.errors import NotFoundError

    row = FlagsRepo.get_by_key(db, flag_key)
    if row is None:
        raise NotFoundError("flag not found")
    return FlagResponse(
        key=row.key,
        value_type=row.value_type,
        default_value=row.default_value,
        description=row.description,
    )


@router.patch("/{flag_key}", response_model=FlagResponse)
def patch_flag(
    flag_key: str,
    payload: FlagUpdateDefault,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER)),
):
    row = FlagsService.update_default(db, flag_key, payload.default_value)
    db.commit()
    return FlagResponse(
        key=row.key,
        value_type=row.value_type,
        default_value=row.default_value,
        description=row.description,
    )
