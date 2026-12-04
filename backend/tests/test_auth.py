"""Authentication, authorization and password-flow tests."""

from __future__ import annotations

import uuid

import pytest


def test_register_and_return_token(client):
    payload = {
        "full_name": "New Person",
        "email": f"new_{uuid.uuid4().hex[:8]}@example.com",
        "password": "ValidPass123",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["access_token"]
    assert body["user"]["email"] == payload["email"]
    assert body["user"]["role"] == "user"
    # The password hash must never be exposed.
    assert "hashed_password" not in body["user"]
    assert "password" not in body["user"]


def test_duplicate_registration_is_rejected(client, user_token, user_credentials):
    response = client.post("/api/auth/register", json=user_credentials)
    assert response.status_code == 409


def test_weak_password_is_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={"full_name": "Weak Pass", "email": f"weak_{uuid.uuid4().hex[:8]}@example.com", "password": "password"},
    )
    assert response.status_code == 422


def test_invalid_email_is_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={"full_name": "Bad Email", "email": "not-an-email", "password": "ValidPass123"},
    )
    assert response.status_code == 422


def test_login_success(client, user_token, user_credentials):
    response = client.post(
        "/api/auth/login",
        json={"email": user_credentials["email"], "password": user_credentials["password"]},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client, user_token, user_credentials):
    response = client.post(
        "/api/auth/login",
        json={"email": user_credentials["email"], "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_login_unknown_email_does_not_leak(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "ghost@example.com", "password": "whatever123"},
    )
    assert response.status_code == 401
    assert "incorrect email or password" in response.json()["detail"].lower()


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_garbage_token(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert response.status_code == 401


def test_me_returns_profile(client, user_headers, user_credentials):
    response = client.get("/api/auth/me", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["email"] == user_credentials["email"]


def test_profile_update(client, user_headers):
    response = client.patch(
        "/api/auth/profile",
        headers=user_headers,
        json={"city": "Pune", "phone": "+91 90000 00000"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["city"] == "Pune"
    assert body["phone"] == "+91 90000 00000"


def test_change_password_flow(client, user_credentials):
    # Create a throwaway account so the shared session user is unaffected.
    email = f"pw_{uuid.uuid4().hex[:8]}@example.com"
    created = client.post(
        "/api/auth/register",
        json={"full_name": "Pw User", "email": email, "password": "OriginalPass123"},
    )
    assert created.status_code == 201
    token = created.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    wrong = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "nope", "new_password": "BrandNew123"},
    )
    assert wrong.status_code == 400

    ok = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "OriginalPass123", "new_password": "BrandNew123"},
    )
    assert ok.status_code == 200

    relogin = client.post("/api/auth/login", json={"email": email, "password": "BrandNew123"})
    assert relogin.status_code == 200


def test_forgot_and_reset_password(client):
    email = f"reset_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/register",
        json={"full_name": "Reset User", "email": email, "password": "InitialPass123"},
    )

    forgot = client.post("/api/auth/forgot-password", json={"email": email})
    assert forgot.status_code == 200
    token = forgot.json().get("reset_token")
    # Non-production returns the token so the flow is testable end-to-end.
    assert token, "development mode should return a reset token"

    reset = client.post(
        "/api/auth/reset-password",
        json={"email": email, "reset_token": token, "new_password": "ResetPass123"},
    )
    assert reset.status_code == 200
    assert client.post("/api/auth/login", json={"email": email, "password": "ResetPass123"}).status_code == 200


def test_forgot_password_does_not_reveal_unknown_accounts(client):
    response = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert response.status_code == 200
    assert "reset_token" not in response.json()


def test_reset_with_invalid_token(client):
    response = client.post(
        "/api/auth/reset-password",
        json={"email": "someone@example.com", "reset_token": "invalid", "new_password": "Whatever123"},
    )
    assert response.status_code == 400


@pytest.mark.parametrize("path", ["/api/admin/users", "/api/admin/overview"])
def test_admin_endpoints_require_admin(client, user_headers, path):
    """A standard user must never reach administrative operations."""
    assert client.get(path).status_code == 401
    assert client.get(path, headers=user_headers).status_code == 403
