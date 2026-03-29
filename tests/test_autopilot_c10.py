from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.repositories.autopilot_repo import AutopilotRepo
from app.services.autopilot_service import AutopilotService
from app.utils.time import now_utc


def _create_flag(client, headers, key: str) -> None:
    response = client.post(
        "/api/v1/flags",
        json={"key": key, "value_type": "string", "default_value": "green"},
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
    traffic_pct: int,
    weight_a: int,
    weight_b: int,
) -> str:
    created = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": flag_key,
            "name": name,
            "traffic_allocation_pct": traffic_pct,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": weight_a, "is_control": True},
                {"key": "B", "value": "red", "weight_pct": weight_b, "is_control": False},
            ],
            "metric_keys": ["conversion_rate", "error_rate", "latency_avg"],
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


def _ensure_event_type(
    client, headers, key: str, *, requires_exposure: bool, required: list[str]
) -> None:
    response = client.post(
        "/api/v1/event-catalog",
        json={
            "key": key,
            "name": key,
            "requires_exposure": requires_exposure,
            "required_props_json": required,
        },
        headers=headers,
    )
    assert response.status_code == 200


def _find_decision_for_variant(client, headers, *, flag_key: str, variant_key: str) -> str:
    for idx in range(1, 5000):
        response = client.post(
            "/api/v1/decide",
            json={
                "subject_id": f"ap-subject-{variant_key}-{idx}",
                "attributes": {},
                "flag_keys": [flag_key],
            },
            headers=headers,
        )
        assert response.status_code == 200
        item = response.json()["decisions"][0]
        if item["source"] == "experiment" and item["variant_key"] == variant_key:
            return item["decision_id"]
    raise AssertionError(f"failed to find decision for variant {variant_key}")


def _shift_plan_transition_back(client, *, experiment_id: str, minutes: int) -> None:
    db = client.app.state.testing_session_factory()
    try:
        plan = AutopilotRepo.get_plan_by_experiment(db, experiment_id)
        assert plan is not None
        plan.last_transition_at = now_utc() - timedelta(minutes=minutes)
        db.commit()
    finally:
        db.close()


def _evaluate(client, *, experiment_id: str) -> dict:
    db = client.app.state.testing_session_factory()
    try:
        result = AutopilotService.evaluate_for_experiment(db, experiment_id=experiment_id)
        db.commit()
        return result
    finally:
        db.close()


def test_autopilot_step_up_when_gates_pass(client, experimenter_headers, admin_headers):
    _ensure_event_type(
        client, experimenter_headers, "exposure", requires_exposure=False, required=[]
    )
    _create_flag(client, experimenter_headers, "ap_flag_step_up")
    experiment_id = _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="ap_flag_step_up",
        name="autopilot step-up",
        traffic_pct=20,
        weight_a=10,
        weight_b=10,
    )

    plan = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/plan",
        json={
            "mode": "manual",
            "steps": [20, 40],
            "min_step_minutes": 1,
            "min_exposures_total": 2,
            "min_exposures_per_variant": 1,
            "max_error_rate": 1.0,
            "max_latency_avg": 10000,
            "safety_action": "pause",
        },
        headers=experimenter_headers,
    )
    assert plan.status_code == 200

    started = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/start",
        headers=experimenter_headers,
    )
    assert started.status_code == 200

    decision_a = _find_decision_for_variant(
        client, experimenter_headers, flag_key="ap_flag_step_up", variant_key="A"
    )
    decision_b = _find_decision_for_variant(
        client, experimenter_headers, flag_key="ap_flag_step_up", variant_key="B"
    )
    now = datetime.now(timezone.utc).isoformat()
    events = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "ap-step-up-a",
                    "decision_id": decision_a,
                    "event_key": "exposure",
                    "occurred_at": now,
                    "props": {},
                },
                {
                    "event_id": "ap-step-up-b",
                    "decision_id": decision_b,
                    "event_key": "exposure",
                    "occurred_at": now,
                    "props": {},
                },
            ]
        },
        headers=experimenter_headers,
    )
    assert events.status_code == 200

    _shift_plan_transition_back(client, experiment_id=experiment_id, minutes=2)
    result = _evaluate(client, experiment_id=experiment_id)
    assert result["decision"] == "step_up"

    plan_after = client.get(
        f"/api/v1/experiments/{experiment_id}/autopilot/plan",
        headers=admin_headers,
    )
    assert plan_after.status_code == 200
    assert plan_after.json()["current_step_index"] == 1

    exp_after = client.get(f"/api/v1/experiments/{experiment_id}", headers=admin_headers)
    assert exp_after.status_code == 200
    assert exp_after.json()["traffic_allocation_pct"] == 40


def test_autopilot_hold_and_pause_on_safety(client, experimenter_headers, admin_headers):
    _ensure_event_type(
        client, experimenter_headers, "exposure", requires_exposure=False, required=[]
    )
    _ensure_event_type(client, experimenter_headers, "error", requires_exposure=True, required=[])
    _create_flag(client, experimenter_headers, "ap_flag_safety")
    experiment_id = _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="ap_flag_safety",
        name="autopilot safety",
        traffic_pct=40,
        weight_a=20,
        weight_b=20,
    )

    plan = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/plan",
        json={
            "mode": "manual",
            "steps": [20, 40],
            "min_step_minutes": 1,
            "min_exposures_total": 10,
            "min_exposures_per_variant": 1,
            "max_error_rate": 0.19,
            "max_latency_avg": 10000,
            "safety_action": "pause",
        },
        headers=experimenter_headers,
    )
    assert plan.status_code == 200
    started = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/start",
        headers=experimenter_headers,
    )
    assert started.status_code == 200
    _shift_plan_transition_back(client, experiment_id=experiment_id, minutes=2)

    hold_result = _evaluate(client, experiment_id=experiment_id)
    assert hold_result["decision"] == "hold_insufficient_total"

    decision_a = _find_decision_for_variant(
        client, experimenter_headers, flag_key="ap_flag_safety", variant_key="A"
    )
    decision_b = _find_decision_for_variant(
        client, experimenter_headers, flag_key="ap_flag_safety", variant_key="B"
    )
    now = datetime.now(timezone.utc).isoformat()
    batch_events = []
    for idx in range(5):
        batch_events.append(
            {
                "event_id": f"ap-safety-exp-a-{idx}",
                "decision_id": decision_a,
                "event_key": "exposure",
                "occurred_at": now,
                "props": {},
            }
        )
        batch_events.append(
            {
                "event_id": f"ap-safety-exp-b-{idx}",
                "decision_id": decision_b,
                "event_key": "exposure",
                "occurred_at": now,
                "props": {},
            }
        )
    batch_events.append(
        {
            "event_id": "ap-safety-err-1",
            "decision_id": decision_a,
            "event_key": "error",
            "occurred_at": now,
            "props": {},
        }
    )
    batch_events.append(
        {
            "event_id": "ap-safety-err-2",
            "decision_id": decision_b,
            "event_key": "error",
            "occurred_at": now,
            "props": {},
        }
    )
    ingested = client.post(
        "/api/v1/events/batch",
        json={"events": batch_events},
        headers=experimenter_headers,
    )
    assert ingested.status_code == 200

    safety_result = _evaluate(client, experiment_id=experiment_id)
    assert safety_result["decision"] in {"pause", "rollback_to_control", "step_back"}

    exp_after = client.get(f"/api/v1/experiments/{experiment_id}", headers=admin_headers)
    assert exp_after.status_code == 200
    assert exp_after.json()["status"] in {"paused", "completed", "running"}


def test_autopilot_stop_and_override_audit(client, experimenter_headers, admin_headers):
    _create_flag(client, experimenter_headers, "ap_flag_override")
    experiment_id = _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="ap_flag_override",
        name="autopilot override",
        traffic_pct=40,
        weight_a=20,
        weight_b=20,
    )

    plan = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/plan",
        json={
            "mode": "manual",
            "steps": [20, 40],
            "min_step_minutes": 1,
            "min_exposures_total": 1,
            "min_exposures_per_variant": 1,
            "max_error_rate": 1.0,
            "max_latency_avg": 10000,
            "safety_action": "step_back",
        },
        headers=experimenter_headers,
    )
    assert plan.status_code == 200

    started = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/start",
        headers=experimenter_headers,
    )
    assert started.status_code == 200

    overridden = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/override-step",
        json={"target_step_index": 0, "reason": "manual check"},
        headers=experimenter_headers,
    )
    assert overridden.status_code == 200
    assert overridden.json()["current_step_index"] == 0

    stopped = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/stop",
        headers=experimenter_headers,
    )
    assert stopped.status_code == 200
    assert stopped.json()["is_enabled"] is False

    history = client.get(
        f"/api/v1/experiments/{experiment_id}/autopilot/history",
        headers=admin_headers,
    )
    assert history.status_code == 200
    decision_types = [item["decision_type"] for item in history.json()["items"]]
    assert "started" in decision_types
    assert "manual_override" in decision_types
    assert "stopped" in decision_types


def test_autopilot_safety_step_back(client, experimenter_headers, admin_headers):
    _ensure_event_type(
        client, experimenter_headers, "exposure", requires_exposure=False, required=[]
    )
    _ensure_event_type(client, experimenter_headers, "error", requires_exposure=True, required=[])
    _create_flag(client, experimenter_headers, "ap_flag_step_back")
    experiment_id = _create_running_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="ap_flag_step_back",
        name="autopilot step back",
        traffic_pct=40,
        weight_a=20,
        weight_b=20,
    )

    plan = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/plan",
        json={
            "mode": "manual",
            "steps": [20, 40],
            "min_step_minutes": 1,
            "min_exposures_total": 2,
            "min_exposures_per_variant": 1,
            "max_error_rate": 0.1,
            "max_latency_avg": 10000,
            "safety_action": "step_back",
        },
        headers=experimenter_headers,
    )
    assert plan.status_code == 200

    started = client.post(
        f"/api/v1/experiments/{experiment_id}/autopilot/start",
        headers=experimenter_headers,
    )
    assert started.status_code == 200
    _shift_plan_transition_back(client, experiment_id=experiment_id, minutes=2)

    decision_a = _find_decision_for_variant(
        client, experimenter_headers, flag_key="ap_flag_step_back", variant_key="A"
    )
    decision_b = _find_decision_for_variant(
        client, experimenter_headers, flag_key="ap_flag_step_back", variant_key="B"
    )
    now = datetime.now(timezone.utc).isoformat()
    ingested = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "event_id": "ap-step-back-exp-a",
                    "decision_id": decision_a,
                    "event_key": "exposure",
                    "occurred_at": now,
                    "props": {},
                },
                {
                    "event_id": "ap-step-back-exp-b",
                    "decision_id": decision_b,
                    "event_key": "exposure",
                    "occurred_at": now,
                    "props": {},
                },
                {
                    "event_id": "ap-step-back-err-a",
                    "decision_id": decision_a,
                    "event_key": "error",
                    "occurred_at": now,
                    "props": {},
                },
                {
                    "event_id": "ap-step-back-err-b",
                    "decision_id": decision_b,
                    "event_key": "error",
                    "occurred_at": now,
                    "props": {},
                },
            ]
        },
        headers=experimenter_headers,
    )
    assert ingested.status_code == 200

    result = _evaluate(client, experiment_id=experiment_id)
    assert result["decision"] == "step_back"

    plan_after = client.get(
        f"/api/v1/experiments/{experiment_id}/autopilot/plan",
        headers=admin_headers,
    )
    assert plan_after.status_code == 200
    assert plan_after.json()["current_step_index"] == 0

    exp_after = client.get(f"/api/v1/experiments/{experiment_id}", headers=admin_headers)
    assert exp_after.status_code == 200
    assert exp_after.json()["traffic_allocation_pct"] == 20
