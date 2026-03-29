from __future__ import annotations

from app.utils.jsondsl import evaluate_rule


class TargetingService:
    @staticmethod
    def applies(rule: dict | None, attributes: dict) -> bool:
        return evaluate_rule(rule, attributes)
