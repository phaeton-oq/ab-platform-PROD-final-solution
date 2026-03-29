from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.repositories.users_repo import UsersRepo
from app.schemas.users import UserCreate, UserResponse, UserUpdate

router = APIRouter(prefix="/api/v1/users", tags=["users"])


def _to_response(row) -> UserResponse:
    return UserResponse(
        id=row.id,
        email=row.email,
        name=row.name,
        role=row.role,
        is_active=row.is_active,
    )


@router.post("", response_model=UserResponse)
def create_user(payload: UserCreate, db=Depends(get_db_dep), _=Depends(require_roles(Role.ADMIN))):
    user = UsersRepo.create(
        db,
        user_id=payload.id,
        email=payload.email,
        name=payload.name,
        role=payload.role,
    )
    db.commit()
    return _to_response(user)


@router.get("", response_model=list[UserResponse])
def list_users(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.VIEWER)),
):
    return [_to_response(item) for item in UsersRepo.list(db, limit=limit, offset=offset)]


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: str, db=Depends(get_db_dep), _=Depends(require_roles(Role.ADMIN, Role.VIEWER))
):
    row = UsersRepo.get(db, user_id)
    if row is None:
        from app.core.errors import NotFoundError

        raise NotFoundError("user not found")
    return _to_response(row)


@router.patch("/{user_id}", response_model=UserResponse)
def patch_user(
    user_id: str,
    payload: UserUpdate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN)),
):
    from app.core.errors import NotFoundError

    row = UsersRepo.get(db, user_id)
    if row is None:
        raise NotFoundError("user not found")

    UsersRepo.update(
        db,
        row,
        email=payload.email,
        name=payload.name,
        role=payload.role,
        is_active=payload.is_active,
    )
    db.commit()
    return _to_response(row)
