from __future__ import annotations


def _prepare_running_experiment(client, experimenter_headers, admin_headers):
    flag = client.post(
        "/api/v1/flags",
        json={"key": "button_color", "value_type": "string", "default_value": "green"},
        headers=experimenter_headers,
    )
    assert flag.status_code == 200

    exp = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": "button_color",
            "name": "button color test",
            "traffic_allocation_pct": 20,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": 10, "is_control": True},
                {"key": "B", "value": "red", "weight_pct": 10, "is_control": False},
            ],
            "metric_keys": [],
        },
        headers=experimenter_headers,
    )
    assert exp.status_code == 200
    experiment_id = exp.json()["id"]

    submit = client.post(
        f"/api/v1/experiments/{experiment_id}/submit-review", headers=experimenter_headers
    )
    assert submit.status_code == 200
    approve = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "approved"},
        headers=admin_headers,
    )
    assert approve.status_code == 200
    start = client.post(f"/api/v1/experiments/{experiment_id}/start", headers=experimenter_headers)
    assert start.status_code == 200


def test_decide_determinism_and_default(client, experimenter_headers, admin_headers):
    _prepare_running_experiment(client, experimenter_headers, admin_headers)

    first = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-42", "attributes": {"country": "RU"}, "flag_keys": ["button_color"]},
        headers=experimenter_headers,
    )
    assert first.status_code == 200

    second = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-42", "attributes": {"country": "RU"}, "flag_keys": ["button_color"]},
        headers=experimenter_headers,
    )
    assert second.status_code == 200

    first_value = first.json()["decisions"][0]["value"]
    second_value = second.json()["decisions"][0]["value"]
    assert first_value == second_value

    default_case = client.post(
        "/api/v1/decide",
        json={"subject_id": "u-404", "attributes": {}, "flag_keys": ["unknown_flag"]},
        headers=experimenter_headers,
    )
    assert default_case.status_code == 200
    assert default_case.json()["decisions"][0]["source"] == "default"
