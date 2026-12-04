"""Dataset explorer and dataset-upload tests."""

from __future__ import annotations

import io
import json


def test_dataset_summary_structure(client):
    response = client.get("/api/dataset/summary")
    assert response.status_code == 200
    body = response.json()

    assert body["total_records"] > 0
    assert body["total_columns"] > 0
    assert len(body["columns"]) == body["total_columns"]
    assert body["info"]["source_label"]

    column_names = {c["name"] for c in body["columns"]}
    assert {"city", "area_sqft", "price_inr"}.issubset(column_names)
    for column in body["columns"]:
        assert {"name", "dtype", "missing", "unique"} <= set(column)


def test_dataset_options_come_from_data(client):
    body = client.get("/api/dataset/options").json()
    assert len(body["cities"]) > 0
    assert isinstance(body["localities_by_city"], dict)
    # Every locality must belong to a city present in the dataset.
    for city in body["localities_by_city"]:
        assert city in body["cities"]


def test_dataset_rows_pagination(client):
    first = client.get("/api/dataset?page=1&page_size=5").json()
    assert len(first["rows"]) == 5
    assert first["page"] == 1
    assert first["total_pages"] >= 1

    second = client.get("/api/dataset?page=2&page_size=5").json()
    assert second["page"] == 2
    assert first["rows"] != second["rows"]


def test_dataset_rows_city_filter(client):
    cities = client.get("/api/dataset/options").json()["cities"]
    target = cities[0]
    body = client.get(f"/api/dataset?city={target}&page_size=10").json()
    assert body["total"] >= 1
    assert all(row["city"] == target for row in body["rows"])


def test_dataset_rows_price_filter(client):
    body = client.get("/api/dataset?min_price=1000000&max_price=5000000&page_size=20").json()
    for row in body["rows"]:
        assert 1_000_000 <= row["price_inr"] <= 5_000_000


def test_dataset_rows_search(client):
    body = client.get("/api/dataset?search=Mumbai").json()
    assert body["total"] >= 1


def _csv_bytes(rows: list[dict]) -> bytes:
    headers = list(rows[0].keys())
    lines = [",".join(headers)]
    for row in rows:
        lines.append(",".join(str(row[h]) for h in headers))
    return "\n".join(lines).encode("utf-8")


def test_upload_validation_requires_admin(client, user_headers):
    csv = _csv_bytes([{"city": "Pune", "area_sqft": 1000, "price_inr": 5000000}])
    response = client.post(
        "/api/dataset/validate",
        headers=user_headers,
        files={"file": ("data.csv", csv, "text/csv")},
    )
    assert response.status_code == 403
    assert client.post("/api/dataset/validate", files={"file": ("d.csv", csv, "text/csv")}).status_code == 401


def test_upload_validation_detects_missing_required_columns(client, admin_headers):
    csv = _csv_bytes([{"something": "x", "nothing": 1}])
    response = client.post(
        "/api/dataset/validate",
        headers=admin_headers,
        files={"file": ("bad.csv", csv, "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert any("city" in error.lower() or "required" in error.lower() for error in body["errors"])


def test_upload_validation_rejects_non_csv(client, admin_headers):
    response = client.post(
        "/api/dataset/validate",
        headers=admin_headers,
        files={"file": ("data.xlsx", b"binary", "application/vnd.ms-excel")},
    )
    assert response.status_code == 200
    assert response.json()["valid"] is False


def test_upload_validation_accepts_canonical_csv(client, admin_headers):
    rows = [
        {
            "city": "Pune", "locality": "Baner", "property_type": "Apartment",
            "area_sqft": 900 + i, "bedrooms": 2, "bathrooms": 2, "balconies": 1,
            "age_years": 3, "furnishing_status": "Furnished", "parking": 1,
            "price_inr": 6_000_000 + i * 1000,
        }
        for i in range(120)
    ]
    response = client.post(
        "/api/dataset/validate",
        headers=admin_headers,
        files={"file": ("good.csv", _csv_bytes(rows), "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is True, body
    assert body["column_mapping"]["city"] == "city"
    assert body["column_mapping"]["price_inr"] == "price_inr"


def test_upload_validation_rejects_clean_dataset(client, admin_headers):
    """Too few usable rows after cleaning must be rejected."""
    rows = [{"city": "Pune", "area_sqft": 900, "price_inr": 5000000} for _ in range(10)]
    response = client.post(
        "/api/dataset/validate",
        headers=admin_headers,
        files={"file": ("tiny.csv", _csv_bytes(rows), "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["valid"] is False


def test_column_mapping_alias_detection(client, admin_headers):
    """Fuzzy alias mapping: 'Super Built up Area' -> area_sqft, 'Price' -> price_inr."""
    rows = [
        {"Location": "Chennai", "Super Built up Area": 1100 + i, "BHK": 2,
         "Price": 5_000_000 + i * 5000}
        for i in range(80)
    ]
    response = client.post(
        "/api/dataset/validate",
        headers=admin_headers,
        files={"file": ("alias.csv", _csv_bytes(rows), "text/csv")},
    )
    body = response.json()
    mapping = body["column_mapping"]
    assert mapping.get("city") == "Location"
    assert mapping.get("area_sqft") == "Super Built up Area"
    assert mapping.get("price_inr") == "Price"


def test_manual_column_mapping_override(client, admin_headers):
    rows = [{"A": "Kolkata", "B": 1000 + i, "C": 4_000_000 + i} for i in range(80)]
    mapping = {"city": "A", "area_sqft": "B", "price_inr": "C"}
    response = client.post(
        "/api/dataset/validate",
        headers=admin_headers,
        files={"file": ("manual.csv", _csv_bytes(rows), "text/csv")},
        data={"column_mapping": json.dumps(mapping)},
    )
    assert response.status_code == 200
    assert response.json()["valid"] is True
