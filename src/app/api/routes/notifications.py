from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db_dep, require_roles
from app.models.base import (
    NotificationDeliveryStatus,
    NotificationEventType,
    Role,
)
from app.repositories.notifications_repo import NotificationsRepo
from app.schemas.notifications import (
    NotificationDeliveryResponse,
    NotificationRuleCreate,
    NotificationRuleResponse,
    NotificationRuleUpdate,
    NotificationTestRequest,
)
from app.services.notifications_service import NotificationsService

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


def _rule_to_response(row) -> NotificationRuleResponse:
    return NotificationRuleResponse(
        id=row.id,
        event_type=row.event_type,
        severity_min=row.severity_min,
        source_scope_type=row.source_scope_type,
        source_scope_id=row.source_scope_id,
        metric_key=row.metric_key,
        channel_type=row.channel_type,
        channel_target=row.channel_target,
        environment=row.environment,
        rate_limit_count=row.rate_limit_count,
        rate_limit_window_seconds=row.rate_limit_window_seconds,
        dedup_window_seconds=row.dedup_window_seconds,
        is_active=row.is_active,
        template_json=row.template_json,
    )


def _delivery_to_response(row) -> NotificationDeliveryResponse:
    return NotificationDeliveryResponse(
        id=row.id,
        rule_id=row.rule_id,
        event_type=row.event_type,
        severity=row.severity,
        status=row.status,
        channel_type=row.channel_type,
        channel_target=row.channel_target,
        dedup_key=row.dedup_key,
        experiment_id=row.experiment_id,
        payload_json=row.payload_json,
        error_text=row.error_text,
        occurred_at=row.occurred_at,
        sent_at=row.sent_at,
    )


@router.post("/rules", response_model=NotificationRuleResponse)
def create_rule(
    payload: NotificationRuleCreate,
    db=Depends(get_db_dep),
    actor=Depends(require_roles(Role.ADMIN)),
):
    from app.models.notification import NotificationRule

    row = NotificationsRepo.create_rule(
        db,
        NotificationRule(
            event_type=payload.event_type,
            severity_min=payload.severity_min,
            source_scope_type=payload.source_scope_type,
            source_scope_id=payload.source_scope_id,
            metric_key=payload.metric_key,
            channel_type=payload.channel_type,
            channel_target=payload.channel_target,
            environment=payload.environment,
            rate_limit_count=payload.rate_limit_count,
            rate_limit_window_seconds=payload.rate_limit_window_seconds,
            dedup_window_seconds=payload.dedup_window_seconds,
            template_json=payload.template_json,
            created_by=actor.id,
        ),
    )
    db.commit()
    return _rule_to_response(row)


@router.get("/rules", response_model=list[NotificationRuleResponse])
def list_rules(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = NotificationsRepo.list_rules(db, limit=limit, offset=offset)
    return [_rule_to_response(row) for row in rows]


@router.patch("/rules/{rule_id}", response_model=NotificationRuleResponse)
def patch_rule(
    rule_id: str,
    payload: NotificationRuleUpdate,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN)),
):
    from app.core.errors import NotFoundError

    row = NotificationsRepo.get_rule(db, rule_id)
    if row is None:
        raise NotFoundError("notification rule not found")

    if payload.severity_min is not None:
        row.severity_min = payload.severity_min
    if payload.source_scope_type is not None:
        row.source_scope_type = payload.source_scope_type
    if payload.source_scope_id is not None:
        row.source_scope_id = payload.source_scope_id
    if payload.metric_key is not None:
        row.metric_key = payload.metric_key
    if payload.channel_target is not None:
        row.channel_target = payload.channel_target
    if payload.environment is not None:
        row.environment = payload.environment
    if payload.rate_limit_count is not None:
        row.rate_limit_count = payload.rate_limit_count
    if payload.rate_limit_window_seconds is not None:
        row.rate_limit_window_seconds = payload.rate_limit_window_seconds
    if payload.dedup_window_seconds is not None:
        row.dedup_window_seconds = payload.dedup_window_seconds
    if payload.template_json is not None:
        row.template_json = payload.template_json
    if payload.is_active is not None:
        row.is_active = payload.is_active

    db.commit()
    return _rule_to_response(row)


@router.get("/deliveries", response_model=list[NotificationDeliveryResponse])
def list_deliveries(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    event_type: NotificationEventType | None = Query(default=None),
    status: NotificationDeliveryStatus | None = Query(default=None),
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN, Role.EXPERIMENTER, Role.APPROVER, Role.VIEWER)),
):
    rows = NotificationsRepo.list_deliveries(
        db, limit=limit, offset=offset, event_type=event_type, status=status
    )
    return [_delivery_to_response(row) for row in rows]


@router.post("/test", response_model=list[NotificationDeliveryResponse])
def send_test_notification(
    payload: NotificationTestRequest,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN)),
):
    rows = NotificationsService.emit(
        db,
        event_type=payload.event_type,
        severity=payload.severity,
        title=payload.title,
        message=payload.message,
        experiment_id=payload.experiment_id,
        metadata=payload.metadata,
    )
    db.commit()
    return [_delivery_to_response(row) for row in rows]
