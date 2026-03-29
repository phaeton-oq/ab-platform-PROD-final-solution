from __future__ import annotations


def _create_flag(client, headers, key: str) -> None:
    response = client.post(
        "/api/v1/flags",
        json={"key": key, "value_type": "string", "default_value": "green"},
        headers=headers,
    )
    assert response.status_code == 200


def _create_and_complete_experiment(
    client,
    *,
    headers,
    admin_headers,
    flag_key: str,
    name: str,
    metric_keys: list[str] | None = None,
) -> str:
    metric_keys = metric_keys or ["conversion_rate"]
    created = client.post(
        "/api/v1/experiments",
        json={
            "flag_key": flag_key,
            "name": name,
            "traffic_allocation_pct": 100,
            "variants": [
                {"key": "A", "value": "blue", "weight_pct": 50, "is_control": True},
                {"key": "B", "value": "red", "weight_pct": 50, "is_control": False},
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

    complete = client.post(
        f"/api/v1/experiments/{experiment_id}/complete",
        json={"outcome": "no_effect", "comment": "finished for learning"},
        headers=headers,
    )
    assert complete.status_code == 200
    return experiment_id


def test_learnings_create_patch_list_revisions(client, experimenter_headers, admin_headers):
    _create_flag(client, experimenter_headers, "learning_flag_1")
    experiment_id = _create_and_complete_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="learning_flag_1",
        name="learning exp 1",
    )

    created = client.post(
        "/api/v1/learnings",
        json={
            "experiment_id": experiment_id,
            "title": "Button color test",
            "hypothesis": "Blue increases conversion",
            "primary_metric_key": "conversion_rate",
            "guardrail_keys": ["error_rate"],
            "outcome": "no_effect",
            "action": "continue",
            "summary": "No stat-significant change",
            "tags": ["checkout", "button"],
            "context_json": {"platform": "web"},
            "report_url": "https://demo.local/report/1",
            "ticket_url": "https://demo.local/ticket/1",
        },
        headers=experimenter_headers,
    )
    assert created.status_code == 200
    learning_id = created.json()["id"]

    patched = client.patch(
        f"/api/v1/learnings/{learning_id}",
        json={
            "summary": "Still no effect after re-check",
            "tags": ["checkout", "button", "abtest"],
        },
        headers=experimenter_headers,
    )
    assert patched.status_code == 200
    assert patched.json()["summary"] == "Still no effect after re-check"

    listed = client.get(
        "/api/v1/learnings?q=button&tag=abtest&outcome=no_effect",
        headers=admin_headers,
    )
    assert listed.status_code == 200
    assert listed.json()["items"]
    assert listed.json()["items"][0]["id"] == learning_id

    revisions = client.get(f"/api/v1/learnings/{learning_id}/revisions", headers=admin_headers)
    assert revisions.status_code == 200
    assert len(revisions.json()) >= 2


def test_learnings_similar_scoring(client, experimenter_headers, admin_headers):
    _create_flag(client, experimenter_headers, "same_flag")
    _create_flag(client, experimenter_headers, "other_flag")

    base_exp = _create_and_complete_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="same_flag",
        name="base exp",
        metric_keys=["conversion_rate", "error_rate"],
    )
    similar_exp = _create_and_complete_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="same_flag",
        name="similar exp",
        metric_keys=["conversion_rate"],
    )
    other_exp = _create_and_complete_experiment(
        client,
        headers=experimenter_headers,
        admin_headers=admin_headers,
        flag_key="other_flag",
        name="other exp",
        metric_keys=["latency_avg"],
    )

    base_learning = client.post(
        "/api/v1/learnings",
        json={
            "experiment_id": base_exp,
            "title": "Base learning",
            "hypothesis": "Base hypothesis",
            "primary_metric_key": "conversion_rate",
            "guardrail_keys": ["error_rate"],
            "outcome": "rollout",
            "action": "rollout",
            "summary": "Base summary",
            "tags": ["checkout", "ui"],
            "context_json": {},
        },
        headers=experimenter_headers,
    )
    assert base_learning.status_code == 200

    candidate_high = client.post(
        "/api/v1/learnings",
        json={
            "experiment_id": similar_exp,
            "title": "Candidate high score",
            "hypothesis": "Very similar",
            "primary_metric_key": "conversion_rate",
            "guardrail_keys": ["error_rate"],
            "outcome": "rollout",
            "action": "rollout",
            "summary": "High score candidate",
            "tags": ["checkout", "ui"],
            "context_json": {},
        },
        headers=experimenter_headers,
    )
    assert candidate_high.status_code == 200
    high_learning_id = candidate_high.json()["id"]

    candidate_low = client.post(
        "/api/v1/learnings",
        json={
            "experiment_id": other_exp,
            "title": "Candidate low score",
            "hypothesis": "Different",
            "primary_metric_key": "latency_avg",
            "guardrail_keys": ["error_rate"],
            "outcome": "rollback",
            "action": "rollback",
            "summary": "Low score candidate",
            "tags": ["search"],
            "context_json": {},
        },
        headers=experimenter_headers,
    )
    assert candidate_low.status_code == 200

    similar = client.get(f"/api/v1/learnings/similar/{base_exp}?limit=10", headers=admin_headers)
    assert similar.status_code == 200
    items = similar.json()["items"]
    assert items
    assert items[0]["learning_id"] == high_learning_id
    assert items[0]["score"] >= items[-1]["score"]
