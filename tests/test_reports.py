from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _bootstrap_report_env(client, experimenter_headers, admin_headers):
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
        headers=experimenter_headers,
    )

    client.post(
        "/api/v1/flags",
        json={"key": "homepage_banner", "value_type": "string", "default_value": "control"},
        headers=experimenter_headers,
    )

    exp = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": "homepage_banner",
            "name": "banner test",
            "traffic_allocation_pct": 20,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": 10, "is_control": True},
                {"key": "B", "value": "red", "weight_pct": 10, "is_control": False},
            ],
            "metric_keys": ["conversion_rate"],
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


def test_reports_period_and_variant_slice(client, experimenter_headers, admin_headers):
    experiment_id = _bootstrap_report_env(client, experimenter_headers, admin_headers)

    now = datetime.now(timezone.utc)
    decision = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-report", "attributes": {}, "flag_keys": ["homepage_banner"]},
        headers=experimenter_headers,
    )
    decision_id = decision.json()["decisions"][0]["decision_id"]

    events = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-r-exp",
                    "decision_id": decision_id,
                    "event_key": "exposure",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
                {
                    "event_id": "evt-r-conv",
                    "decision_id": decision_id,
                    "event_key": "conversion",
                    "occurred_at": now.isoformat(),
                    "props": {},
                },
            ]
        },
        headers=experimenter_headers,
    )
    assert events.status_code == 200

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
