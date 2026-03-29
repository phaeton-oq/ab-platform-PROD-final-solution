from __future__ import annotations


def _create_flag(client, headers):
    response = client.post(
        "/api/v1/flags",
        json={"key": "button_color", "value_type": "string", "default_value": "green"},
        headers=headers,
    )
    assert response.status_code == 200


def _create_experiment(client, headers):
    response = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": "button_color",
            "name": "button color test",
            "traffic_allocation_pct": 20,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": 10, "is_control": True},
                {"key": "B", "value": "red", "weight_pct": 10, "is_control": False},
            ],
            "targeting_rule_json": None,
            "metric_keys": [],
        },
        headers=headers,
    )
    assert response.status_code == 200
    return response.json()["id"]


def test_experiment_lifecycle(client, experimenter_headers, admin_headers):
    _create_flag(client, experimenter_headers)
    experiment_id = _create_experiment(client, experimenter_headers)

    submit = client.post(
        f"/api/v1/experiments/{experiment_id}/submit-review",
        headers=experimenter_headers,
    )
    assert submit.status_code == 200
    assert submit.json()["status"] == "in_review"

    start_before_approval = client.post(
        f"/api/v1/experiments/{experiment_id}/start",
        headers=experimenter_headers,
    )
    assert start_before_approval.status_code == 409

    approve = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "ok"},
        headers=admin_headers,
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    started = client.post(
        f"/api/v1/experiments/{experiment_id}/start", headers=experimenter_headers
    )
    assert started.status_code == 200
    assert started.json()["status"] == "running"

    paused = client.post(f"/api/v1/experiments/{experiment_id}/pause", headers=experimenter_headers)
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    resumed = client.post(
        f"/api/v1/experiments/{experiment_id}/resume", headers=experimenter_headers
    )
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "running"

    completed = client.post(
        f"/api/v1/experiments/{experiment_id}/complete",
        json={"outcome": "no_effect", "comment": "no significant effect"},
        headers=experimenter_headers,
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    archived = client.post(
        f"/api/v1/experiments/{experiment_id}/archive", headers=experimenter_headers
    )
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
