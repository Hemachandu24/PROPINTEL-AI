"""PDF valuation report tests."""

from __future__ import annotations

import uuid

import pytest


def test_report_requires_auth(client, model_available):
    if not model_available:
        pytest.skip("No trained model registered.")
    assert client.get("/api/reports/prediction/1").status_code == 401


def test_report_downloads_valid_pdf(client, model_available, user_headers, sample_property):
    if not model_available:
        pytest.skip("No trained model registered.")

    created = client.post("/api/predict", headers=user_headers, json=sample_property).json()
    prediction_id = created["prediction_id"]

    response = client.get(f"/api/reports/prediction/{prediction_id}", headers=user_headers)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]

    content = response.content
    assert content.startswith(b"%PDF"), "response is not a PDF"
    assert len(content) > 2000, "PDF looks suspiciously small"
    assert b"PROPINTEL" in content


def test_report_for_missing_prediction(client, user_headers):
    assert client.get("/api/reports/prediction/99999999", headers=user_headers).status_code == 404


def test_report_access_is_scoped_to_owner(client, model_available, user_headers, sample_property, admin_headers):
    if not model_available:
        pytest.skip("No trained model registered.")

    created = client.post("/api/predict", headers=user_headers, json=sample_property).json()
    prediction_id = created["prediction_id"]

    email = f"intruder_{uuid.uuid4().hex[:8]}@example.com"
    other = client.post(
        "/api/auth/register",
        json={"full_name": "Intruder", "email": email, "password": "IntruderPass123"},
    ).json()
    other_headers = {"Authorization": f"Bearer {other['access_token']}"}

    assert client.get(f"/api/reports/prediction/{prediction_id}", headers=other_headers).status_code == 403
    # Administrators may access any report.
    assert client.get(f"/api/reports/prediction/{prediction_id}", headers=admin_headers).status_code == 200
