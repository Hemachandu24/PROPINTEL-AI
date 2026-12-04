"""Analytics endpoint tests (dashboard + market explorer data)."""

from __future__ import annotations


def test_analytics_overview(client):
    body = client.get("/api/analytics/overview").json()
    assert body["dataset"]["total_records"] > 0
    assert body["prices"]["average_price_inr"] > 0
    assert body["model"]["algorithm"] == "Multiple Linear Regression"
    assert isinstance(body["predictions"]["total_predictions"], int)


def test_analytics_overview_marks_synthetic_provenance(client):
    """The UI must always be able to show where the data came from."""
    body = client.get("/api/analytics/overview").json()
    assert body["dataset"]["source_label"]
    assert body["dataset"]["source_tag"]


def test_analytics_cities(client):
    body = client.get("/api/analytics/cities").json()
    assert len(body["cities"]) > 0
    for row in body["cities"]:
        assert row["count"] > 0
        assert row["avg_price_inr"] > 0
        assert row["avg_price_per_sqft_inr"] > 0
    # Sorted by descending average price.
    prices = [row["avg_price_inr"] for row in body["cities"]]
    assert prices == sorted(prices, reverse=True)


def test_analytics_price_distribution(client):
    body = client.get("/api/analytics/price-distribution").json()
    assert len(body["bins"]) > 1
    assert sum(b["count"] for b in body["bins"]) > 0
    for b in body["bins"]:
        assert b["bin_end_inr"] >= b["bin_start_inr"]


def test_my_summary_guest(client):
    body = client.get("/api/analytics/my-summary").json()
    assert body["authenticated"] is False
    assert body["total_predictions"] == 0


def test_my_summary_authenticated(client, model_available, user_headers, sample_property):
    if not model_available:
        pytest.skip("No trained model registered.")
    client.post("/api/predict", headers=user_headers, json=sample_property)
    body = client.get("/api/analytics/my-summary", headers=user_headers).json()
    assert body["authenticated"] is True
    assert body["total_predictions"] >= 1
