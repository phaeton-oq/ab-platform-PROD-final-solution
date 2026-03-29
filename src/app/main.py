from __future__ import annotations

import logging
import time

from fastapi import FastAPI, Request

from app.api.routes.admin_jobs import router as admin_jobs_router
from app.api.routes.approver_groups import router as approver_groups_router
from app.api.routes.auth import router as auth_router
from app.api.routes.autopilot import router as autopilot_router
from app.api.routes.decide import router as decide_router
from app.api.routes.event_catalog import router as event_catalog_router
from app.api.routes.events import router as events_router
from app.api.routes.experiments import router as experiments_router
from app.api.routes.flags import router as flags_router
from app.api.routes.guardrails import router as guardrails_router
from app.api.routes.health import router as health_router
from app.api.routes.learnings import router as learnings_router
from app.api.routes.metric_catalog import router as metric_catalog_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.reports import router as reports_router
from app.api.routes.users import router as users_router
from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler
from app.core.logging import configure_logging
from app.db.session import SessionLocal, create_schema_if_needed
from app.models.base import Role
from app.models.event_type import EventType
from app.models.metric import Metric
from app.observability.metrics import (
    HTTP_DURATION_SECONDS,
    HTTP_ERRORS_TOTAL,
    HTTP_REQUESTS_TOTAL,
    render_metrics,
)
from app.observability.tracing import ensure_request_id
from app.repositories.event_catalog_repo import EventCatalogRepo
from app.repositories.metric_catalog_repo import MetricCatalogRepo
from app.repositories.users_repo import UsersRepo
from app.workers.scheduler import scheduler

logger = logging.getLogger(__name__)

app = FastAPI(title="AB Platform", version="0.1.0")
app.add_exception_handler(AppError, app_error_handler)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(approver_groups_router)
app.include_router(users_router)
app.include_router(flags_router)
app.include_router(experiments_router)
app.include_router(decide_router)
app.include_router(event_catalog_router)
app.include_router(metric_catalog_router)
app.include_router(events_router)
app.include_router(reports_router)
app.include_router(guardrails_router)
app.include_router(notifications_router)
app.include_router(learnings_router)
app.include_router(autopilot_router)
app.include_router(admin_jobs_router)


@app.get("/metrics")
def metrics():
    return render_metrics()


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = ensure_request_id(request)
    start = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    except Exception:
        logger.exception(
            "unhandled_error", extra={"request_id": request_id, "path": request.url.path}
        )
        raise
    finally:
        duration = time.perf_counter() - start
        path = request.url.path
        method = request.method

        HTTP_REQUESTS_TOTAL.labels(method=method, path=path, status=str(status_code)).inc()
        HTTP_DURATION_SECONDS.labels(method=method, path=path).observe(duration)
        if status_code >= 500:
            HTTP_ERRORS_TOTAL.labels(path=path).inc()

        logger.info(
            "http_request",
            extra={
                "request_id": request_id,
                "method": method,
                "path": path,
                "status_code": status_code,
                "duration_ms": round(duration * 1000, 2),
            },
        )


def _seed_defaults() -> None:
    db = SessionLocal()
    try:
        if UsersRepo.get(db, "admin") is None:
            UsersRepo.create(
                db,
                user_id="admin",
                email="admin@local",
                name="admin",
                role=Role.ADMIN,
            )

        default_events = [
            {
                "key": "exposure",
                "name": "Exposure",
                "description": "Variant exposure event",
                "required_props_json": [],
                "requires_exposure": False,
            },
            {
                "key": "conversion",
                "name": "Conversion",
                "description": "Target conversion event",
                "required_props_json": [],
                "requires_exposure": True,
            },
            {
                "key": "error",
                "name": "Error",
                "description": "Error event",
                "required_props_json": [],
                "requires_exposure": True,
            },
            {
                "key": "latency",
                "name": "Latency",
                "description": "Latency event",
                "required_props_json": ["latency_ms"],
                "requires_exposure": True,
            },
        ]
        for item in default_events:
            if EventCatalogRepo.get_by_key(db, item["key"]) is None:
                EventCatalogRepo.create(db, EventType(**item))

        default_metrics = [
            {
                "key": "exposures",
                "name": "Exposures",
                "description": "Exposure count",
                "formula_json": {"kind": "event_count", "event_key": "exposure"},
                "requires_exposure": False,
                "is_guardrail": False,
            },
            {
                "key": "conversions",
                "name": "Conversions",
                "description": "Conversion count",
                "formula_json": {"kind": "event_count", "event_key": "conversion"},
                "requires_exposure": True,
                "is_guardrail": False,
            },
            {
                "key": "conversion_rate",
                "name": "Conversion rate",
                "description": "Conversions / exposures",
                "formula_json": {
                    "kind": "rate",
                    "numerator_event": "conversion",
                    "denominator_event": "exposure",
                },
                "requires_exposure": True,
                "is_guardrail": False,
            },
            {
                "key": "error_rate",
                "name": "Error rate",
                "description": "Errors / exposures",
                "formula_json": {
                    "kind": "rate",
                    "numerator_event": "error",
                    "denominator_event": "exposure",
                },
                "requires_exposure": True,
                "is_guardrail": True,
            },
            {
                "key": "latency_avg",
                "name": "Average latency",
                "description": "Average latency (ms)",
                "formula_json": {"kind": "latency_avg"},
                "requires_exposure": True,
                "is_guardrail": True,
            },
        ]
        for item in default_metrics:
            if MetricCatalogRepo.get_by_key(db, item["key"]) is None:
                MetricCatalogRepo.create(db, Metric(**item))

        db.commit()
    except Exception:
        db.rollback()
        logger.exception("seed_defaults_failed")
        raise
    finally:
        db.close()


@app.on_event("startup")
def on_startup() -> None:
    configure_logging()
    create_schema_if_needed()
    _seed_defaults()
    if get_settings().enable_scheduler:
        scheduler.start()


@app.on_event("shutdown")
def on_shutdown() -> None:
    scheduler.stop()
