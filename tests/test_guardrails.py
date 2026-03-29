from __future__ import annotations

from datetime import datetime, timezone

from app.main import app
from app.services.guardrails_service import GuardrailsService


def _setup_guardrail_case(client, experimenter_headers, admin_headers):
    client.post(
        "/api/v1/event-catalog",
        json={
            "key": "exposure",
            "name": "Exposure",
            "requires_exposure": False,
            "required_props_json": [],
        },
        headers=experimenter_headers,
    )
    client.post(
        "/api/v1/event-catalog",
        json={
            "key": "error",
            "name": "Error",
            "requires_exposure": True,
            "required_props_json": [],
        },
        headers=experimenter_headers,
    )

    client.post(
        "/api/v1/metric-catalog",
        json={
            "key": "error_rate",
            "name": "Error Rate",
            "formula_json": {
                "kind": "rate",
                "numerator_event": "error",
                "denominator_event": "exposure",
            },
            "requires_exposure": True,
            "is_guardrail": True,
        },
        headers=experimenter_headers,
    )

    client.post(
        "/api/v1/flags",
        json={"key": "search_algo", "value_type": "string", "default_value": "v1"},
        headers=experimenter_headers,
    )

    exp = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": "search_algo",
            "name": "search quality",
            "traffic_allocation_pct": 20,
            "variants": [
                {"key": "A", "value": "v2", "weight_pct": 10, "is_control": True},
                {"key": "B", "value": "v3", "weight_pct": 10, "is_control": False},
            ],
            "metric_keys": ["error_rate"],
        },
        headers=experimenter_headers,
    )
    experiment_id = exp.json()["id"]

    client.post(f"/api/v1/experiments/{experiment_id}/submit-review", headers=experimenter_headers)
    client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "ok"},
        headers=admin_headers,
    )
    client.post(f"/api/v1/experiments/{experiment_id}/start", headers=experimenter_headers)

    guardrail = client.post(
        f"/api/v1/experiments/{experiment_id}/guardrails",
        json={
            "metric_key": "error_rate",
            "threshold": 0.1,
            "window_minutes": 10,
            "action": "pause",
        },
        headers=experimenter_headers,
    )
    assert guardrail.status_code == 200

    return experiment_id


def test_guardrails_trigger_and_audit(client, experimenter_headers, admin_headers):
    experiment_id = _setup_guardrail_case(client, experimenter_headers, admin_headers)
    now = datetime.now(timezone.utc)

    decision_id = None
    for idx in range(300):
        decision = client.post(
            "/api/v1/decide",
            json={"subject_id": f"u-guard-{idx}", "attributes": {}, "flag_keys": ["search_algo"]},
            headers=experimenter_headers,
        )
        item = decision.json()["decisions"][0]
        if item["source"] == "experiment":
            decision_id = item["decision_id"]
            break

    assert decision_id is not None, "failed to allocate any subject into experiment traffic"

    events = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-g-exp",
                    "decision_id": decision_id,
                    "event_key": "exposure",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
                {
                    "event_id": "evt-g-err",
                    "decision_id": decision_id,
                    "event_key": "error",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
            ]
        },
        headers=experimenter_headers,
    )
    assert events.status_code == 200

    session_factory = app.state.testing_session_factory
    db = session_factory()
    try:
        GuardrailsService.evaluate_all(db)
        db.commit()
    finally:
        db.close()

    experiment = client.get(f"/api/v1/experiments/{experiment_id}", headers=experimenter_headers)
    assert experiment.status_code == 200
    assert experiment.json()["status"] in {"paused", "completed"}

    triggers = client.get("/api/v1/guardrails/triggers", headers=experimenter_headers)
    assert triggers.status_code == 200
    assert len(triggers.json()) >= 1
