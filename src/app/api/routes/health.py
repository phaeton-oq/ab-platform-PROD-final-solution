from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.db.health import is_ready

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready():
    if is_ready():
        return {"status": "ready"}
    return JSONResponse(status_code=503, content={"status": "not_ready"})


@router.get("/ping")
def ping() -> dict[str, str]:
    return {"ping": "pong"}
