from __future__ import annotations


def _create_flag(client, headers, key: str) -> None:
    response = client.post(
        "/api/v1/flags",
        json={"key": key, "value_type": "string", "default_value": "green"},
        headers=headers,
    )
    assert response.status_code == 200


def _create_experiment(client, headers, flag_key: str, name: str) -> str:
    response = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": flag_key,
            "name": name,
            "traffic_allocation_pct": 100,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": 50, "is_control": True},
                {"key": "B", "value": "red", "weight_pct": 50, "is_control": False},
            ],
            "metric_keys": ["conversion_rate"],
        },
        headers=headers,
    )
    assert response.status_code == 200
    return response.json()["id"]


def test_notifications_lifecycle_and_dry_run_delivery(client, experimenter_headers, admin_headers):
    create_rule = client.post(
        "/api/v1/notifications/rules",
        json={
            "event_type": "experiment_started",
            "severity_min": "info",
            "source_scope_type": "all",
            "channel_type": "webhook",
            "channel_target": "mock://alerts",
            "rate_limit_count": 10,
            "rate_limit_window_seconds": 300,
            "dedup_window_seconds": 10,
        },
        headers=admin_headers,
    )
    assert create_rule.status_code == 200

    _create_flag(client, experimenter_headers, "notif_flag_1")
    experiment_id = _create_experiment(client, experimenter_headers, "notif_flag_1", "notif exp 1")

    submit = client.post(
        f"/api/v1/experiments/{experiment_id}/submit-review",
        headers=experimenter_headers,
    )
    assert submit.status_code == 200
    approve = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "ok"},
        headers=admin_headers,
    )
    assert approve.status_code == 200
    start = client.post(
        f"/api/v1/experiments/{experiment_id}/start",
        headers=experimenter_headers,
    )
    assert start.status_code == 200

    deliveries = client.get(
        "/api/v1/notifications/deliveries?event_type=experiment_started",
        headers=admin_headers,
    )
    assert deliveries.status_code == 200
    items = deliveries.json()
    assert items
    assert items[0]["event_type"] == "experiment_started"
    assert items[0]["status"] in {"dry_run", "sent"}


def test_notifications_dedup(client, admin_headers):
    create_rule = client.post(
        "/api/v1/notifications/rules",
        json={
            "event_type": "test",
            "severity_min": "info",
            "source_scope_type": "all",
            "channel_type": "telegram",
            "channel_target": "mock://telegram-chat",
            "rate_limit_count": 10,
            "rate_limit_window_seconds": 300,
            "dedup_window_seconds": 3600,
        },
        headers=admin_headers,
    )
    assert create_rule.status_code == 200

    payload = {
        "event_type": "test",
        "severity": "info",
        "title": "dedup check",
        "message": "same key",
        "metadata": {"dedup_key": "same-key"},
    }
    first = client.post("/api/v1/notifications/test", json=payload, headers=admin_headers)
    second = client.post("/api/v1/notifications/test", json=payload, headers=admin_headers)
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()
    assert second.json()[0]["status"] == "skipped_dedup"


def test_notifications_rate_limit(client, admin_headers):
    create_rule = client.post(
        "/api/v1/notifications/rules",
        json={
            "event_type": "test",
            "severity_min": "info",
            "source_scope_type": "all",
            "channel_type": "slack",
            "channel_target": "mock://slack-channel",
            "rate_limit_count": 1,
            "rate_limit_window_seconds": 3600,
            "dedup_window_seconds": 0,
        },
        headers=admin_headers,
    )
    assert create_rule.status_code == 200

    first = client.post(
        "/api/v1/notifications/test",
        json={
            "event_type": "test",
            "severity": "info",
            "title": "rate check 1",
            "message": "m1",
            "metadata": {"dedup_key": "rate-1"},
        },
        headers=admin_headers,
    )
    second = client.post(
        "/api/v1/notifications/test",
        json={
            "event_type": "test",
            "severity": "info",
            "title": "rate check 2",
            "message": "m2",
            "metadata": {"dedup_key": "rate-2"},
        },
        headers=admin_headers,
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()
    assert second.json()[0]["status"] == "skipped_rate_limit"
