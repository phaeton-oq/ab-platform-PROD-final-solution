from __future__ import annotations

from datetime import datetime

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.notification import NotificationDelivery, NotificationRule


class NotificationsRepo:
    @staticmethod
    def create_rule(db: Session, row: NotificationRule) -> NotificationRule:
        db.add(row)
        db.flush()
        return row

    @staticmethod
    def get_rule(db: Session, rule_id: str) -> NotificationRule | None:
        return db.get(NotificationRule, rule_id)

    @staticmethod
    def list_rules(db: Session, *, limit: int, offset: int) -> list[NotificationRule]:
        stmt = select(NotificationRule).order_by(desc(NotificationRule.created_at)).offset(offset)
        stmt = stmt.limit(limit)
        return list(db.scalars(stmt))

    @staticmethod
    def list_active_rules_by_event(db: Session, *, event_type) -> list[NotificationRule]:
        stmt = select(NotificationRule).where(
            NotificationRule.is_active.is_(True), NotificationRule.event_type == event_type
        )
        return list(db.scalars(stmt))

    @staticmethod
    def create_delivery(db: Session, row: NotificationDelivery) -> NotificationDelivery:
        db.add(row)
        db.flush()
        return row

    @staticmethod
    def list_deliveries(
        db: Session,
        *,
        limit: int,
        offset: int,
        event_type=None,
        status=None,
    ) -> list[NotificationDelivery]:
        stmt = select(NotificationDelivery).order_by(desc(NotificationDelivery.id)).offset(offset)
        if event_type is not None:
            stmt = stmt.where(NotificationDelivery.event_type == event_type)
        if status is not None:
            stmt = stmt.where(NotificationDelivery.status == status)
        stmt = stmt.limit(limit)
        return list(db.scalars(stmt))

    @staticmethod
    def list_recent_for_rule_dedup(
        db: Session,
        *,
        rule_id: str,
        dedup_key: str,
        since_dt: datetime,
    ) -> list[NotificationDelivery]:
        stmt = select(NotificationDelivery).where(
            NotificationDelivery.rule_id == rule_id,
            NotificationDelivery.dedup_key == dedup_key,
            NotificationDelivery.sent_at >= since_dt,
        )
        return list(db.scalars(stmt))

    @staticmethod
    def count_recent_for_rule(
        db: Session,
        *,
        rule_id: str,
        since_dt: datetime,
    ) -> int:
        stmt = select(NotificationDelivery).where(
            NotificationDelivery.rule_id == rule_id, NotificationDelivery.sent_at >= since_dt
        )
        return len(list(db.scalars(stmt)))
