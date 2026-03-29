from __future__ import annotations

from datetime import datetime, timezone

from app.core.config import get_settings


def _create_user(client, headers, *, user_id: str, role: str) -> None:
    response = client.post(
        "/api/v1/users",
        json={
            "id": user_id,
            "email": f"{user_id}@local",
            "name": user_id,
            "role": role,
        },
        headers=headers,
    )
    assert response.status_code == 200


def _create_flag(client, headers, key: str) -> None:
    response = client.post(
        "/api/v1/flags",
        json={"key": key, "value_type": "string", "default_value": "green"},
        headers=headers,
    )
    assert response.status_code == 200


def _create_experiment(client, headers, *, flag_key: str, name: str) -> str:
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
            "metric_keys": [],
        },
        headers=headers,
    )
    assert response.status_code == 200
    return response.json()["id"]


def test_group_review_policy_assigned_vs_unassigned(client, experimenter_headers, admin_headers):
    # Persist experimenter actor in DB (dependency writes are committed by endpoint transaction).
    _create_flag(client, experimenter_headers, "policy_seed_flag")
    owner_id = experimenter_headers["X-User-Id"]

    _create_user(client, admin_headers, user_id="apr-allowed", role="approver")
    _create_user(client, admin_headers, user_id="apr-blocked", role="approver")

    policy = client.put(
        f"/api/v1/approver-groups/{owner_id}",
        json={"min_approvals": 1, "approver_ids": ["apr-allowed"]},
        headers=admin_headers,
    )
    assert policy.status_code == 200
    policy_json = policy.json()
    assert policy_json["fallback_policy"] is False
    assert policy_json["approver_ids"] == ["apr-allowed"]

    _create_flag(client, experimenter_headers, "policy_flag")
    experiment_id = _create_experiment(
        client,
        experimenter_headers,
        flag_key="policy_flag",
        name="policy experiment",
    )

    submit = client.post(
        f"/api/v1/experiments/{experiment_id}/submit-review",
        headers=experimenter_headers,
    )
    assert submit.status_code == 200

    blocked = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "try approve"},
        headers={"X-User-Id": "apr-blocked", "X-Role": "approver"},
    )
    assert blocked.status_code == 403

    allowed = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "ok"},
        headers={"X-User-Id": "apr-allowed", "X-Role": "approver"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["status"] == "approved"


def test_rejected_reopen_cycle(client, experimenter_headers, admin_headers):
    _create_flag(client, experimenter_headers, "reopen_flag")
    experiment_id = _create_experiment(
        client,
        experimenter_headers,
        flag_key="reopen_flag",
        name="reopen experiment",
    )

    submit = client.post(
        f"/api/v1/experiments/{experiment_id}/submit-review",
        headers=experimenter_headers,
    )
    assert submit.status_code == 200

    rejected = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "reject", "comment": "no"},
        headers=admin_headers,
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"

    patch_before = client.patch(
        f"/api/v1/experiments/{experiment_id}",
        json={"name": "should fail"},
        headers=experimenter_headers,
    )
    assert patch_before.status_code == 409

    reopened = client.post(
        f"/api/v1/experiments/{experiment_id}/reopen",
        headers=experimenter_headers,
    )
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "draft"

    patched = client.patch(
        f"/api/v1/experiments/{experiment_id}",
        json={"name": "reworked"},
        headers=experimenter_headers,
    )
    assert patched.status_code == 200

    resubmit = client.post(
        f"/api/v1/experiments/{experiment_id}/submit-review",
        headers=experimenter_headers,
    )
    assert resubmit.status_code == 200
    assert resubmit.json()["status"] == "in_review"


def test_list_pagination_for_core_lists(client, experimenter_headers, admin_headers):
    _create_user(client, admin_headers, user_id="viewer-1", role="viewer")
    _create_user(client, admin_headers, user_id="viewer-2", role="viewer")
    _create_user(client, admin_headers, user_id="viewer-3", role="viewer")

    users_page = client.get("/api/v1/users?limit=2&offset=1", headers=admin_headers)
    assert users_page.status_code == 200
    assert len(users_page.json()) == 2

    for idx in range(4):
        _create_flag(client, experimenter_headers, f"p_flag_{idx}")
    flags_page = client.get("/api/v1/flags?limit=2&offset=1", headers=experimenter_headers)
    assert flags_page.status_code == 200
    assert len(flags_page.json()) == 2

    for idx in range(3):
        exp_id = _create_experiment(
            client,
            experimenter_headers,
            flag_key=f"p_flag_{idx}",
            name=f"paged experiment {idx}",
        )
        assert exp_id
    experiments_page = client.get(
        "/api/v1/experiments?limit=2&offset=1",
        headers=experimenter_headers,
    )
    assert experiments_page.status_code == 200
    assert len(experiments_page.json()["items"]) == 2


def test_events_batch_limit_guardrail(client, experimenter_headers):
    max_size = get_settings().events_batch_max_size
    now = datetime.now(timezone.utc).isoformat()
    payload = {
        "events": [
            {
                "event_id": f"too-many-{idx}",
                "decision_id": "any",
                "event_key": "exposure",
                "occurred_at": now,
                "props": {},
            }
            for idx in range(max_size + 1)
        ]
    }

    response = client.post("/api/v1/events/batch", json=payload, headers=experimenter_headers)
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    assert body["details"]["max_size"] == max_size
    assert body["details"]["received"] == max_size + 1


def test_review_approvals_count_only_current_round(client, experimenter_headers, admin_headers):
    owner_id = experimenter_headers["X-User-Id"]
    _create_flag(client, experimenter_headers, "review_round_seed_flag")
    _create_user(client, admin_headers, user_id="apr-r1", role="approver")
    _create_user(client, admin_headers, user_id="apr-r2", role="approver")

    policy = client.put(
        f"/api/v1/approver-groups/{owner_id}",
        json={"min_approvals": 2, "approver_ids": ["apr-r1", "apr-r2"]},
        headers=admin_headers,
    )
    assert policy.status_code == 200

    _create_flag(client, experimenter_headers, "review_round_flag")
    experiment_id = _create_experiment(
        client,
        experimenter_headers,
        flag_key="review_round_flag",
        name="review round strict counting",
    )

    submit_round_1 = client.post(
        f"/api/v1/experiments/{experiment_id}/submit-review",
        headers=experimenter_headers,
    )
    assert submit_round_1.status_code == 200
    assert submit_round_1.json()["status"] == "in_review"

    approve_round_1 = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "approve in round 1"},
        headers={"X-User-Id": "apr-r1", "X-Role": "approver"},
    )
    assert approve_round_1.status_code == 200
    assert approve_round_1.json()["status"] == "in_review"

    request_changes_round_1 = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "request_changes", "comment": "need edits"},
        headers={"X-User-Id": "apr-r2", "X-Role": "approver"},
    )
    assert request_changes_round_1.status_code == 200
    assert request_changes_round_1.json()["status"] == "draft"

    updated = client.patch(
        f"/api/v1/experiments/{experiment_id}",
        json={"name": "review round strict counting v2"},
        headers=experimenter_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "draft"

    submit_round_2 = client.post(
        f"/api/v1/experiments/{experiment_id}/submit-review",
        headers=experimenter_headers,
    )
    assert submit_round_2.status_code == 200
    assert submit_round_2.json()["status"] == "in_review"

    approve_round_2_only = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "approve in round 2"},
        headers={"X-User-Id": "apr-r2", "X-Role": "approver"},
    )
    assert approve_round_2_only.status_code == 200
    assert approve_round_2_only.json()["status"] == "in_review"

    second_approve_round_2 = client.post(
        f"/api/v1/experiments/{experiment_id}/review",
        json={"decision": "approve", "comment": "second approve in round 2"},
        headers={"X-User-Id": "apr-r1", "X-Role": "approver"},
    )
    assert second_approve_round_2.status_code == 200
    assert second_approve_round_2.json()["status"] == "approved"


def test_admin_jobs_run_access_control(client, admin_headers, experimenter_headers):
    admin_call = client.post("/api/v1/admin/jobs/run", headers=admin_headers)
    assert admin_call.status_code == 200
    body = admin_call.json()
    assert set(body.keys()) == {"pending", "guardrails_fired", "autopilot_decisions"}
    assert set(body["pending"].keys()) == {"reconciled", "expired"}

    forbidden_call = client.post("/api/v1/admin/jobs/run", headers=experimenter_headers)
    assert forbidden_call.status_code == 403
