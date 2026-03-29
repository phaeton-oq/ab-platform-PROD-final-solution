from __future__ import annotations


def test_flags_crud(client, experimenter_headers):
    created = client.post(
        "/api/v1/flags",
        json={
            "key": "button_color",
            "value_type": "string",
            "default_value": "green",
            "description": "button color for checkout",
        },
        headers=experimenter_headers,
    )
    assert created.status_code == 200
    assert created.json()["key"] == "button_color"

    fetched = client.get("/api/v1/flags/button_color", headers=experimenter_headers)
    assert fetched.status_code == 200
    assert fetched.json()["default_value"] == "green"

    patched = client.patch(
        "/api/v1/flags/button_color",
        json={"default_value": "blue"},
        headers=experimenter_headers,
    )
    assert patched.status_code == 200
    assert patched.json()["default_value"] == "blue"
