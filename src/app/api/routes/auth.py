from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_current_actor
from app.schemas.auth import WhoAmIResponse

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.get("/whoami", response_model=WhoAmIResponse)
def whoami(actor=Depends(get_current_actor)) -> WhoAmIResponse:
    return WhoAmIResponse(
        user_id=actor.id,
        role=actor.role,
        name=actor.name,
        email=actor.email,
    )
