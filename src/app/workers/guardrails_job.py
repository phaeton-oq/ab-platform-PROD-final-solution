from __future__ import annotations

import logging

from app.db.session import SessionLocal
from app.services.attribution_service import AttributionService
from app.services.autopilot_service import AutopilotService
from app.services.guardrails_service import GuardrailsService

logger = logging.getLogger(__name__)


def run_guardrails_and_reconcile() -> None:
    db = SessionLocal()
    try:
        triggers = GuardrailsService.evaluate_all(db)
        autopilot = AutopilotService.evaluate_all(db)
        reconciled = AttributionService.reconcile_pending(db)
        db.commit()
        if (
            triggers
            or autopilot
            or reconciled.get("accepted_from_pending")
            or reconciled.get("expired")
        ):
            logger.info(
                "background_cycle",
                extra={
                    "triggers": len(triggers),
                    "autopilot": len(autopilot),
                    "accepted_from_pending": reconciled.get("accepted_from_pending", 0),
                    "expired": reconciled.get("expired", 0),
                },
            )
    except Exception:
        db.rollback()
        logger.exception("background_cycle_failed")
    finally:
        db.close()
