from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _setup(client, experimenter_headers, admin_headers):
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
            "key": "conversion",
            "name": "Conversion",
            "requires_exposure": True,
            "required_props_json": [],
        },
        headers=experimenter_headers,
    )

    client.post(
        "/api/v1/metric-catalog",
        json={
            "key": "conversions",
            "name": "Conversions",
            "formula_json": {"kind": "event_count", "event_key": "conversion"},
            "requires_exposure": True,
            "is_guardrail": False,
        },
        headers=experimenter_headers,
    )

    client.post(
        "/api/v1/flags",
        json={"key": "checkout_button", "value_type": "string", "default_value": "green"},
        headers=experimenter_headers,
    )

    exp = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": "checkout_button",
            "name": "checkout button color",
            "traffic_allocation_pct": 20,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": 10, "is_control": True},
                {"key": "B", "value": "red", "weight_pct": 10, "is_control": False},
            ],
            "metric_keys": ["conversions"],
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
    return experiment_id


def test_events_dedup_and_attribution(client, experimenter_headers, admin_headers):
    experiment_id = _setup(client, experimenter_headers, admin_headers)

    decision = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-1", "attributes": {}, "flag_keys": ["checkout_button"]},
        headers=experimenter_headers,
    )
    decision_id = decision.json()["decisions"][0]["decision_id"]

    now = datetime.now(timezone.utc)

    first = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-conv-1",
                    "decision_id": decision_id,
                    "event_key": "conversion",
                    "occurred_at": now.isoformat(),
                    "props": {},
                }
            ]
        },
        headers=experimenter_headers,
    )
    assert first.status_code == 200
    assert first.json()["accepted"] == 1

    duplicate = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-conv-1",
                    "decision_id": decision_id,
                    "event_key": "conversion",
                    "occurred_at": now.isoformat(),
                    "props": {},
                }
            ]
        },
        headers=experimenter_headers,
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["duplicates"] == 1

    exposure = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-exp-1",
                    "decision_id": decision_id,
                    "event_key": "exposure",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
                {
                    "event_id": "evt-conv-2",
                    "decision_id": decision_id,
                    "event_key": "conversion",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
            ]
        },
        headers=experimenter_headers,
    )
    assert exposure.status_code == 200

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
    variants = report.json()["variants"]
    assert len(variants) == 2
