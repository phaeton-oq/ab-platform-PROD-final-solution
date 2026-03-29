from __future__ import annotations


def test_health_and_ready(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"

    ping = client.get("/ping")
    assert ping.status_code == 200
    assert ping.json()["ping"] == "pong"
