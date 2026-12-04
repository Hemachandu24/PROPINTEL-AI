"""Admin-area tests: user management, overview and audit trail."""

from __future__ import annotations

import uuid


def test_admin_overview_shape(client, admin_headers):
    body = client.get("/api/admin/overview", headers=admin_headers).json()
    for section in ("users", "predictions", "dataset", "models", "training", "health"):
        assert section in body
    assert body["users"]["total"] >= 1
    assert body["users"]["admins"] >= 1
    assert body["dataset"]["active"] is not None
    assert body["dataset"]["active"]["source_label"]


def test_admin_users_list_and_pagination(client, admin_headers):
    body = client.get("/api/admin/users?page=1&page_size=5", headers=admin_headers).json()
    assert len(body["items"]) <= 5
    assert body["total"] >= 1
    for item in body["items"]:
        assert "hashed_password" not in item
        assert {"id", "email", "role", "is_active"} <= set(item)


def test_admin_users_search(client, admin_headers):
    body = client.get("/api/admin/users?search=admin", headers=admin_headers).json()
    assert body["total"] >= 1


def test_admin_can_change_user_role_and_status(client, admin_headers):
    email = f"role_{uuid.uuid4().hex[:8]}@example.com"
    created = client.post(
        "/api/auth/register",
        json={"full_name": "Role Target", "email": email, "password": "RolePass123"},
    ).json()
    user_id = created["user"]["id"]

    promoted = client.patch(
        f"/api/admin/users/{user_id}", headers=admin_headers, json={"role": "admin"}
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "admin"

    deactivated = client.patch(
        f"/api/admin/users/{user_id}", headers=admin_headers, json={"is_active": False}
    )
    assert deactivated.status_code == 200
    assert deactivated.json()["is_active"] is False

    # A deactivated account must not be able to log in.
    login = client.post("/api/auth/login", json={"email": email, "password": "RolePass123"})
    assert login.status_code == 403


def test_admin_cannot_deactivate_self(client, admin_headers, admin_credentials):
    me = client.get("/api/auth/me", headers=admin_headers).json()
    response = client.patch(
        f"/api/admin/users/{me['id']}", headers=admin_headers, json={"is_active": False}
    )
    assert response.status_code == 400


def test_admin_cannot_demote_self(client, admin_headers):
    me = client.get("/api/auth/me", headers=admin_headers).json()
    response = client.patch(
        f"/api/admin/users/{me['id']}", headers=admin_headers, json={"role": "user"}
    )
    assert response.status_code == 400


def test_admin_update_missing_user(client, admin_headers):
    assert client.patch(
        "/api/admin/users/99999999", headers=admin_headers, json={"role": "user"}
    ).status_code == 404


def test_audit_log_records_privileged_actions(client, admin_headers):
    body = client.get("/api/admin/audit-logs?limit=50", headers=admin_headers).json()
    assert "items" in body
    actions = {item["action"] for item in body["items"]}
    # Login events are always recorded.
    assert any(action.startswith("auth.") for action in actions)


def test_audit_actions_endpoint(client, admin_headers):
    body = client.get("/api/admin/audit-actions", headers=admin_headers).json()
    assert isinstance(body["actions"], list)
