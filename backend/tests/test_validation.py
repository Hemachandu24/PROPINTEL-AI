"""Input-validation tests for the prediction boundary."""

from __future__ import annotations

import pytest


@pytest.mark.parametrize(
    "override",
    [
        {"area_sqft": 0},
        {"area_sqft": -500},
        {"area_sqft": 200_000},          # above the 100,000 sqft ceiling
        {"bedrooms": 25},                # above the 20 ceiling
        {"bathrooms": -1},
        {"age_years": 500},
        {"balconies": 99},
        {"city": ""},
    ],
)
def test_invalid_prediction_inputs_are_rejected(client, sample_property, override):
    payload = {**sample_property, **override}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 422, f"expected 422 for {override}, got {response.status_code}"


def test_missing_required_fields_are_rejected(client):
    response = client.post("/api/predict", json={"bedrooms": 2})
    assert response.status_code == 422


def test_optional_features_may_be_omitted(client, model_available):
    """Only city and area are mandatory; the pipeline imputes the rest."""
    if not model_available:
        pytest.skip("No trained model registered.")
    response = client.post("/api/predict", json={"city": "Pune", "area_sqft": 900})
    assert response.status_code == 200
    assert response.json()["predicted_price_inr"] > 0


def test_extra_unknown_fields_are_ignored(client, model_available, sample_property):
    if not model_available:
        pytest.skip("No trained model registered.")
    response = client.post("/api/predict", json={**sample_property, "unknown_field": "ignored"})
    assert response.status_code == 200
