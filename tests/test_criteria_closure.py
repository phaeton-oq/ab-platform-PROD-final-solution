from __future__ import annotations

from datetime import datetime, timezone


def _create_flag(client, headers, key: str, default_value: str = "green") -> None:
    response = client.post(
        "/api/v1/flags",
        json={"key": key, "value_type": "string", "default_value": default_value},
        headers=headers,
    )
    assert response.status_code == 200


def _create_running_experiment(
    client,
    *,
    headers,
    admin_headers,
    flag_key: str,
    name: str,
    weights: tuple[int, int] = (50, 50),
    metric_keys: list[str] | None = None,
) -> str:
    metric_keys = metric_keys or []
    traffic = weights[0] + weights[1]
    created = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": flag_key,
            "name": name,
            "traffic_allocation_pct": traffic,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": weights[0], "is_control": True},
                {"key": "B", "value": "red", "weight_pct": weights[1], "is_control": False},
            ],
            "metric_keys": metric_keys,
        },
        headers=headers,
    )
    assert created.status_code == 200
    experiment_id = created.json()["id"]

    submit = client.post(f"/api/v1/experiments/{experiment_id}/submit-review", headers=headers)
    assert submit.status_code == 200

    approve = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "ok"},
        headers=admin_headers,
    )
    assert approve.status_code == 200

    start = client.post(f"/api/v1/experiments/{experiment_id}/start", headers=headers)
    assert start.status_code == 200
    return experiment_id


def _seed_exposure_event(client, headers) -> None:
    response = client.post(
        "/api/v1/event-catalog",
        json={
            "key": "exposure",
            "name": "Exposure",
            "requires_exposure": False,
            "required_props_json": [],
        },
        headers=headers,
    )
    assert response.status_code == 200


def test_b25_variant_weights_distribution(client, experimenter_headers, admin_headers):
    _create_flag(client, experimenter_headers, "weights_flag")
    _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="weights_flag",
        name="weights distribution",
        weights=(70, 30),
    )

    total = 1000
    count_a = 0
    count_b = 0

    for idx in range(total):
        response = client.post(
            "/api/v1/decide",
            json={"subject_id": f"u-dist-{idx}", "attributes": {}, "flag_keys": ["weights_flag"]},
            headers=experimenter_headers,
        )
        assert response.status_code == 200
        decision = response.json()["decisions"][0]
        assert decision["source"] == "experiment"
        if decision["variant_key"] == "A":
            count_a += 1
        elif decision["variant_key"] == "B":
            count_b += 1

    ratio_a = count_a / total
    ratio_b = count_b / total
    assert 0.62 <= ratio_a <= 0.78
    assert 0.22 <= ratio_b <= 0.38


def test_b41_invalid_event_field_type_rejected_by_schema(client, experimenter_headers):
    bad_payload = {
        "events": [
            {
                "event_id": "evt-invalid-type",
                "decision_id": "any-id",
                "event_key": "exposure",
                "occurred_at": "not-a-datetime",
                "props": {},
            }
        ]
    }
    response = client.post("/api/v1/events/batch", json=bad_payload, headers=experimenter_headers)
    assert response.status_code == 422


def test_b44_exposure_requires_valid_decision_link(client, experimenter_headers, admin_headers):
    _seed_exposure_event(client, experimenter_headers)
    _create_flag(client, experimenter_headers, "link_flag")
    _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="link_flag",
        name="decision link",
    )

    decide = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-link", "attributes": {}, "flag_keys": ["link_flag"]},
        headers=experimenter_headers,
    )
    assert decide.status_code == 200
    valid_decision_id = decide.json()["decisions"][0]["decision_id"]
    now = datetime.now(timezone.utc).isoformat()

    valid_event = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-link-valid",
                    "decision_id": valid_decision_id,
                    "event_key": "exposure",
                    "occurred_at": now,
                    "props": {},
                }
            ]
        },
        headers=experimenter_headers,
    )
    assert valid_event.status_code == 200
    assert valid_event.json()["accepted"] == 1
    assert valid_event.json()["rejected"] == 0

    invalid_event = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "evt-link-invalid",
                    "decision_id": "missing-decision-id",
                    "event_key": "exposure",
                    "occurred_at": now,
                    "props": {},
                }
            ]
        },
        headers=experimenter_headers,
    )
    assert invalid_event.status_code == 200
    assert invalid_event.json()["accepted"] == 0
    assert invalid_event.json()["rejected"] == 1
    assert invalid_event.json()["errors"][0]["error"] == "unknown_decision_id"


def test_b56_user_protection_limits_multi_experiment_participation(
    client, experimenter_headers, admin_headers
):
    _create_flag(client, experimenter_headers, "up_flag_1")
    _create_flag(client, experimenter_headers, "up_flag_2")

    _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="up_flag_1",
        name="user protection #1",
        weights=(100, 0),
    )
    _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="up_flag_2",
        name="user protection #2",
        weights=(100, 0),
    )

    first = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-protected", "attributes": {}, "flag_keys": ["up_flag_1"]},
        headers=experimenter_headers,
    )
    assert first.status_code == 200
    assert first.json()["decisions"][0]["source"] == "experiment"

    second = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-protected", "attributes": {}, "flag_keys": ["up_flag_2"]},
        headers=experimenter_headers,
    )
    assert second.status_code == 200
    second_item = second.json()["decisions"][0]
    assert second_item["source"] == "default"
    assert second_item["reason"] == "user_protection"


def test_b96_large_batch_ingest_with_dedup(client, experimenter_headers, admin_headers):
    _seed_exposure_event(client, experimenter_headers)
    _create_flag(client, experimenter_headers, "load_flag")
    _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="load_flag",
        name="load batch",
    )

    decide = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-load", "attributes": {}, "flag_keys": ["load_flag"]},
        headers=experimenter_headers,
    )
    assert decide.status_code == 200
    decision_id = decide.json()["decisions"][0]["decision_id"]
    now = datetime.now(timezone.utc).isoformat()

    unique_count = 300
    duplicate_count = 50
    events = []
    for idx in range(unique_count):
        events.append(
            {
                "event_id": f"evt-load-{idx}",
                "decision_id": decision_id,
                "event_key": "exposure",
                "occurred_at": now,
                "props": {},
            }
        )
    for idx in range(duplicate_count):
        events.append(
            {
                "event_id": f"evt-load-{idx}",
                "decision_id": decision_id,
                "event_key": "exposure",
                "occurred_at": now,
                "props": {},
            }
        )

    response = client.post(
        "/api/v1/events/batch",
        json={"events": events},
        headers=experimenter_headers,
    )
    assert response.status_code == 200
    result = response.json()
    assert result["accepted"] == unique_count
    assert result["duplicates"] == duplicate_count
    assert result["rejected"] == 0
