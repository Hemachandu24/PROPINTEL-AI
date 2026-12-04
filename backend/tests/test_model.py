"""Machine-Learning Laboratory tests: model loading, metrics and admin training."""

from __future__ import annotations

import pytest


def test_model_info_requires_no_auth_but_reports_real_state(client):
    body = client.get("/api/model/info").json()
    assert "model_available" in body
    assert body["algorithm"] == "Multiple Linear Regression"
    if body["model_available"]:
        assert body["version"] >= 1
        assert body["target"] == "price_inr"


def test_model_metrics_are_real_and_complete(client, model_available):
    if not model_available:
        pytest.skip("No trained model registered.")
    response = client.get("/api/model/metrics")
    assert response.status_code == 200
    body = response.json()

    metrics = body["metrics"]
    for key in ("mae", "mse", "rmse", "r2"):
        assert key in metrics
        assert isinstance(metrics[key], (int, float))
    # A real regression R^2 is bounded by 1.
    assert metrics["r2"] <= 1.0
    assert metrics["rmse"] > 0

    assert body["cross_validation"]["folds"] == 5
    assert len(body["cross_validation"]["r2_scores"]) == 5

    # Coefficients and intercept come from the fitted LinearRegression.
    assert isinstance(body["intercept"], float)
    assert len(body["coefficients"]) > 0
    for coefficient in body["coefficients"]:
        assert {"feature", "coefficient", "direction"} <= set(coefficient)

    assert len(body["comparison"]) >= 1
    assert body["comparison"][0]["model"] == "Multiple Linear Regression"
    assert body["comparison"][0]["is_primary"] is True


def test_model_metrics_consistency_with_registry(client):
    """The API must report exactly what is stored in the model registry."""
    from app.ml import registry

    meta = registry.current_metadata()
    if meta is None:
        pytest.skip("No trained model registered.")
    api_metrics = client.get("/api/model/metrics").json()["metrics"]
    assert api_metrics["r2"] == pytest.approx(meta["metrics"]["r2"], rel=1e-9)
    assert api_metrics["rmse"] == pytest.approx(meta["metrics"]["rmse"], rel=1e-9)


def test_model_history_lists_versions(client, model_available):
    if not model_available:
        pytest.skip("No trained model registered.")
    body = client.get("/api/model/history").json()
    assert len(body["versions"]) >= 1
    assert body["current_version"] is not None


def test_model_plots_payload(client, model_available):
    if not model_available:
        pytest.skip("No trained model registered.")
    body = client.get("/api/model/plots").json()
    assert len(body["residuals"]) > 0
    point = body["residuals"][0]
    assert {"actual", "predicted", "residual"} <= set(point)
    # residual must equal actual - predicted
    assert point["residual"] == pytest.approx(point["actual"] - point["predicted"], rel=1e-6)


def test_training_requires_admin(client, user_headers):
    payload = {"promote": False, "run_comparison": False}
    assert client.post("/api/model/train", json=payload).status_code == 401
    assert client.post("/api/model/train", json=payload, headers=user_headers).status_code == 403


@pytest.mark.slow
def test_admin_can_retrain_and_version_increments(client, admin_headers):
    """Full retraining through the admin API produces a new, validated version."""
    before = client.get("/api/model/history").json()["versions"]
    max_before = max(int(v["version"]) for v in before) if before else 0

    response = client.post(
        "/api/model/train",
        headers=admin_headers,
        json={"promote": False, "run_comparison": False},
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["version"] == max_before + 1
    assert body["metrics"]["r2"] > 0
    assert body["validation"]["passed"] is True
    assert body["n_train"] > body["n_test"]

    after = client.get("/api/model/history").json()["versions"]
    assert len(after) == len(before) + 1
