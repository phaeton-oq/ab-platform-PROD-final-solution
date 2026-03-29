from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.main import app
from app.services.guardrails_service import GuardrailsService


def _seed_catalog(client, headers):
    client.post(
        "/api/v1/event-catalog",
        json={
            "key": "exposure",
            "name": "Exposure",
            "requires_exposure": False,
            "required_props_json": [],
        },
        headers=headers,
    )
    client.post(
        "/api/v1/event-catalog",
        json={
            "key": "conversion",
            "name": "Conversion",
            "requires_exposure": True,
            "required_props_json": [],
        },
        headers=headers,
    )
    client.post(
        "/api/v1/event-catalog",
        json={
            "key": "error",
            "name": "Error",
            "requires_exposure": True,
            "required_props_json": [],
        },
        headers=headers,
    )

    client.post(
        "/api/v1/metric-catalog",
        json={
            "key": "conversion_rate",
            "name": "Conversion Rate",
            "formula_json": {
                "kind": "rate",
                "numerator_event": "conversion",
                "denominator_event": "exposure",
            },
            "requires_exposure": True,
            "is_guardrail": False,
        },
        headers=headers,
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
        headers=headers,
    )


def _start_experiment(client, *, headers, admin_headers) -> str:
    flag = client.post(
        "/api/v1/flags",
        json={"key": "smoke_flag", "value_type": "string", "default_value": "green"},
        headers=headers,
    )
    assert flag.status_code == 200

    exp = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": "smoke_flag",
            "name": "smoke flow",
            "traffic_allocation_pct": 100,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": 50, "is_control": True},
                {"key": "B", "value": "red", "weight_pct": 50, "is_control": False},
            ],
            "metric_keys": ["conversion_rate"],
        },
        headers=headers,
    )
    assert exp.status_code == 200
    exp_id = exp.json()["id"]

    submit = client.post(f"/api/v1/experiments/{exp_id}/submit-review", headers=headers)
    assert submit.status_code == 200

    approve = client.post(
        f"/api/v1/experiments/{exp_id}/review",
        json={"decision": "approve", "comment": "ok"},
        headers=admin_headers,
    )
    assert approve.status_code == 200

    start = client.post(f"/api/v1/experiments/{exp_id}/start", headers=headers)
    assert start.status_code == 200
    return exp_id


def test_full_smoke_flow(client, experimenter_headers, admin_headers):
    # 1) runtime defaults before experiment
    pre = client.post(
        "/api/v1/flags",
        json={"key": "pre_flag", "value_type": "string", "default_value": "off"},
        headers=experimenter_headers,
    )
    assert pre.status_code == 200

    pre_decide = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-pre", "attributes": {}, "flag_keys": ["pre_flag"]},
        headers=experimenter_headers,
    )
    assert pre_decide.status_code == 200
    assert pre_decide.json()["decisions"][0]["source"] == "default"
    assert pre_decide.json()["decisions"][0]["reason"] == "no_active_experiment"

    # 2) setup catalogs + experiment lifecycle
    _seed_catalog(client, experimenter_headers)
    experiment_id = _start_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
    )

    # 3) deterministic decide
    d1 = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-smoke", "attributes": {}, "flag_keys": ["smoke_flag"]},
        headers=experimenter_headers,
    )
    d2 = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-smoke", "attributes": {}, "flag_keys": ["smoke_flag"]},
        headers=experimenter_headers,
    )
    assert d1.status_code == 200
    assert d2.status_code == 200
    i1 = d1.json()["decisions"][0]
    i2 = d2.json()["decisions"][0]
    assert i1["source"] == "experiment"
    assert i2["source"] == "experiment"
    assert i1["value"] == i2["value"]
    assert i1["variant_key"] == i2["variant_key"]

    decision_id = i1["decision_id"]
    now = datetime.now(timezone.utc)

    # 4) events: validation + dedup + accepted path
    bad = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-bad-latency",
                    "decision_id": decision_id,
                    "event_key": "latency",
                    "occurred_at": now.isoformat(),
                    "props": {},
                }
            ]
        },
        headers=experimenter_headers,
    )
    assert bad.status_code == 200
    assert bad.json()["rejected"] == 1

    ok = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-smoke-exp-1",
                    "decision_id": decision_id,
                    "event_key": "exposure",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
                {
                    "event_id": "evt-smoke-conv-1",
                    "decision_id": decision_id,
                    "event_key": "conversion",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
            ]
        },
        headers=experimenter_headers,
    )
    assert ok.status_code == 200
    assert ok.json()["accepted"] == 2

    dup = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-smoke-conv-1",
                    "decision_id": decision_id,
                    "event_key": "conversion",
                    "occurred_at": now.isoformat(),
                    "props": {},
                }
            ]
        },
        headers=experimenter_headers,
    )
    assert dup.status_code == 200
    assert dup.json()["duplicates"] == 1

    # 5) report by period and variants
    report = client.get(
        f"/api/v1/reports/experiments/{experiment_id}",
        params={
            "from": (now - timedelta(hours=1)).isoformat(),
            "to": (now + timedelta(hours=1)).isoformat(),
            "granularity": "hour",
        },
        headers=experimenter_headers,
    )
    assert report.status_code == 200
    data = report.json()
    assert data["experiment_id"] == experiment_id
    assert len(data["variants"]) == 2
    assert "conversion_rate" in data["variants"][0]["metrics"]

    # 6) guardrail setup + trigger + audit
    rule = client.post(
        f"/api/v1/experiments/{experiment_id}/guardrails",
        json={
            "metric_key": "error_rate",
            "threshold": 0.1,
            "window_minutes": 10,
            "action": "pause",
        },
        headers=experimenter_headers,
    )
    assert rule.status_code == 200

    err_events = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-smoke-err-exp-1",
                    "decision_id": decision_id,
                    "event_key": "exposure",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
                {
                    "event_id": "evt-smoke-err-1",
                    "decision_id": decision_id,
                    "event_key": "error",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
            ]
        },
        headers=experimenter_headers,
    )
    assert err_events.status_code == 200

    session_factory = app.state.testing_session_factory
    db = session_factory()
    try:
        GuardrailsService.evaluate_all(db)
        db.commit()
    finally:
        db.close()

    exp_after = client.get(f"/api/v1/experiments/{experiment_id}", headers=experimenter_headers)
    assert exp_after.status_code == 200
    assert exp_after.json()["status"] in {"paused", "completed"}

    triggers = client.get("/api/v1/guardrails/triggers", headers=experimenter_headers)
    assert triggers.status_code == 200
    assert len(triggers.json()) >= 1
