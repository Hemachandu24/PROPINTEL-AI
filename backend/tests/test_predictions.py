"""Prediction, comparison and prediction-history tests."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.usefixtures("model_available")


def _require_model(model_available):
    if not model_available:
        pytest.skip("No trained model registered - run `python ml/train.py` first.")


def test_predict_returns_real_model_output(client, model_available, sample_property):
    _require_model(model_available)
    response = client.post("/api/predict", json=sample_property)
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["predicted_price_inr"] > 0
    assert body["price_per_sqft_inr"] > 0
    assert body["model"]["name"] == "Multiple Linear Regression"
    assert body["model"]["version"] is not None
    # Indian number formatting with the rupee sign.
    assert body["predicted_price_formatted"].startswith("₹")
    assert body["disclaimer"]


def test_predict_is_deterministic(client, model_available, sample_property):
    """The same inputs must always produce the same model output."""
    _require_model(model_available)
    first = client.post("/api/predict", json=sample_property).json()["predicted_price_inr"]
    second = client.post("/api/predict", json=sample_property).json()["predicted_price_inr"]
    assert first == second


def test_predict_scales_with_area(client, model_available, sample_property):
    """A larger property must be predicted as more expensive."""
    _require_model(model_available)
    small = {**sample_property, "area_sqft": 700}
    large = {**sample_property, "area_sqft": 3000}
    small_price = client.post("/api/predict", json=small).json()["predicted_price_inr"]
    large_price = client.post("/api/predict", json=large).json()["predicted_price_inr"]
    assert large_price > small_price


def test_predict_guest_is_not_saved(client, model_available, sample_property):
    _require_model(model_available)
    body = client.post("/api/predict", json={**sample_property, "save": True}).json()
    # No Authorization header -> guest -> nothing persisted.
    assert body["prediction_id"] is None


def test_predict_authenticated_user_saves_history(client, model_available, user_headers, sample_property):
    _require_model(model_available)
    body = client.post("/api/predict", headers=user_headers, json=sample_property).json()
    assert body["prediction_id"] is not None

    history = client.get("/api/predictions", headers=user_headers).json()
    assert history["total"] >= 1
    assert any(item["id"] == body["prediction_id"] for item in history["items"])


def test_prediction_history_filters_by_city(client, model_available, user_headers, sample_property):
    _require_model(model_available)
    client.post("/api/predict", headers=user_headers, json={**sample_property, "city": "Chennai"})

    filtered = client.get("/api/predictions?city=Chennai", headers=user_headers).json()
    assert all(item["city"] == "Chennai" for item in filtered["items"])


def test_prediction_history_search(client, model_available, user_headers, sample_property):
    _require_model(model_available)
    client.post("/api/predict", headers=user_headers, json={**sample_property, "city": "Hyderabad"})
    result = client.get("/api/predictions?search=hyder", headers=user_headers).json()
    assert result["total"] >= 1


def test_prediction_history_requires_auth(client):
    assert client.get("/api/predictions").status_code == 401


def test_get_and_delete_own_prediction(client, model_available, user_headers, sample_property):
    _require_model(model_available)
    created = client.post("/api/predict", headers=user_headers, json=sample_property).json()
    prediction_id = created["prediction_id"]

    detail = client.get(f"/api/predictions/{prediction_id}", headers=user_headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == prediction_id

    assert client.delete(f"/api/predictions/{prediction_id}", headers=user_headers).status_code == 204
    assert client.get(f"/api/predictions/{prediction_id}", headers=user_headers).status_code == 404


def test_user_cannot_read_another_users_prediction(client, model_available, user_headers, sample_property, admin_headers):
    _require_model(model_available)
    created = client.post("/api/predict", headers=user_headers, json=sample_property).json()
    # Admin can read it (privileged), a second standard user cannot.
    other = client.post(
        "/api/auth/register",
        json={"full_name": "Other", "email": "other_user@example.com", "password": "OtherPass123"},
    )
    if other.status_code in (200, 201):
        other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
        assert client.get(f"/api/predictions/{created['prediction_id']}", headers=other_headers).status_code == 403
    assert client.get(f"/api/predictions/{created['prediction_id']}", headers=admin_headers).status_code == 200


def test_delete_missing_prediction(client, user_headers):
    assert client.delete("/api/predictions/99999999", headers=user_headers).status_code == 404


def test_compare_two_and_three_properties(client, model_available, sample_property):
    _require_model(model_available)
    properties = [
        {**sample_property, "label": "Small Flat", "area_sqft": 700, "bedrooms": 1},
        {**sample_property, "label": "Family Home", "area_sqft": 1600, "bedrooms": 3},
        {**sample_property, "label": "Large Villa", "area_sqft": 3200, "bedrooms": 5, "property_type": "Villa"},
    ]
    response = client.post("/api/compare", json={"properties": properties})
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["results"]) == 3
    assert body["cheapest"] == "Small Flat"
    assert body["most_expensive"] == "Large Villa"
    assert body["spread_inr"] > 0


def test_compare_rejects_one_property(client, sample_property):
    response = client.post("/api/compare", json={"properties": [sample_property]})
    assert response.status_code == 422


def test_compare_rejects_more_than_three(client, sample_property):
    response = client.post("/api/compare", json={"properties": [sample_property] * 4})
    assert response.status_code == 422
