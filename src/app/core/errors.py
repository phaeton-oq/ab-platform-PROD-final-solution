from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: str = "app_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}


class NotFoundError(AppError):
    def __init__(
        self, message: str = "not found", *, details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(message, status_code=404, code="not_found", details=details)


class ForbiddenError(AppError):
    def __init__(
        self, message: str = "forbidden", *, details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(message, status_code=403, code="forbidden", details=details)


class UnauthorizedError(AppError):
    def __init__(
        self,
        message: str = "unauthorized",
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, status_code=401, code="unauthorized", details=details)


class ConflictError(AppError):
    def __init__(self, message: str = "conflict", *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, status_code=409, code="conflict", details=details)


class ValidationFailure(AppError):
    def __init__(
        self,
        message: str = "validation failed",
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, status_code=422, code="validation_error", details=details)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "request_id": getattr(request.state, "request_id", None),
            }
        },
    )
