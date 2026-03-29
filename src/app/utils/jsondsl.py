from __future__ import annotations

from typing import Any


def _value_for(attrs: dict[str, Any], field: str) -> Any:
    return attrs.get(field)


def evaluate_rule(rule: dict[str, Any] | None, attrs: dict[str, Any]) -> bool:
    if not rule:
        return True

    op = str(rule.get("op", "")).upper()
    if op in {"AND", "OR"}:
        items = rule.get("conditions", [])
        if not isinstance(items, list):
            return False
        evaluated = [evaluate_rule(item, attrs) for item in items]
        return all(evaluated) if op == "AND" else any(evaluated)

    if op == "NOT":
        item = rule.get("condition")
        if not isinstance(item, dict):
            return False
        return not evaluate_rule(item, attrs)

    field = rule.get("field")
    cmp_op = str(rule.get("op", "")).upper()
    expected = rule.get("value")
    if not isinstance(field, str):
        return False

    actual = _value_for(attrs, field)
    if actual is None:
        return False

    if cmp_op == "==":
        return actual == expected
    if cmp_op == "!=":
        return actual != expected
    if cmp_op == "IN":
        return isinstance(expected, list) and actual in expected
    if cmp_op == "NOT IN":
        return isinstance(expected, list) and actual not in expected
    if cmp_op == ">":
        return actual > expected
    if cmp_op == ">=":
        return actual >= expected
    if cmp_op == "<":
        return actual < expected
    if cmp_op == "<=":
        return actual <= expected

    return False
