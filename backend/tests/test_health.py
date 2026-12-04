"""Health and system-information tests."""

from __future__ import annotations


def test_health_returns_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in ("ok", "degraded")
    assert body["app"] == "PROPINTEL AI"
    assert body["database"] == "connected"


def test_api_root_metadata(client):
    response = client.get("/api")
    assert response.status_code == 200
    body = response.json()
    assert body["primary_algorithm"] == "Multiple Linear Regression"
    assert body["docs"] == "/docs"


def test_openapi_schema_is_generated(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for expected in (
        "/api/health",
        "/api/auth/register",
        "/api/auth/login",
        "/api/predict",
        "/api/predictions",
        "/api/compare",
        "/api/dataset",
        "/api/dataset/summary",
        "/api/model/info",
        "/api/model/metrics",
        "/api/model/history",
        "/api/model/train",
        "/api/analytics/overview",
        "/api/analytics/cities",
        "/api/analytics/price-distribution",
        "/api/reports/prediction/{prediction_id}",
        "/api/admin/users",
        "/api/admin/overview",
    ):
        assert expected in paths, f"missing documented endpoint: {expected}"
