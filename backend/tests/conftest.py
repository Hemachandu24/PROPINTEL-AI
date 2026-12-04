"""Shared pytest fixtures for the PROPINTEL AI backend test suite.

Environment is configured *before* the application is imported so that the
tests run against an isolated SQLite database and a test-only JWT secret.
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "test_propintel.db"

# --- Environment must be set before `app` is imported ---------------------
os.environ["ENVIRONMENT"] = "test"
os.environ["DEBUG"] = "false"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["JWT_SECRET_KEY"] = "pytest-only-secret-key-not-for-production"
os.environ["ADMIN_EMAIL"] = "admin@propintel.ai"
os.environ["ADMIN_PASSWORD"] = "Admin@12345"
os.environ["ADMIN_FULL_NAME"] = "PROPINTEL Administrator"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"


def _reset_test_database() -> None:
    for suffix in ("", "-journal", "-wal", "-shm"):
        candidate = Path(f"{TEST_DB}{suffix}")
        if candidate.exists():
            candidate.unlink()


_reset_test_database()


@pytest.fixture(scope="session")
def client():
    """A TestClient with the real application lifespan (DB init, admin seed, sync)."""
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def admin_credentials() -> dict:
    return {"email": os.environ["ADMIN_EMAIL"], "password": os.environ["ADMIN_PASSWORD"]}


@pytest.fixture(scope="session")
def admin_token(client, admin_credentials) -> str:
    response = client.post("/api/auth/login", json=admin_credentials)
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def admin_headers(admin_token) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture(scope="session")
def user_credentials() -> dict:
    unique = uuid.uuid4().hex[:10]
    return {
        "full_name": "Test Analyst",
        "email": f"analyst_{unique}@example.com",
        "password": "StrongPass123",
    }


@pytest.fixture(scope="session")
def user_token(client, user_credentials) -> str:
    response = client.post("/api/auth/register", json=user_credentials)
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def user_headers(user_token) -> dict:
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture(scope="session")
def sample_property() -> dict:
    return {
        "city": "Bengaluru",
        "locality": "Whitefield",
        "property_type": "Apartment",
        "area_sqft": 1450,
        "bedrooms": 3,
        "bathrooms": 2,
        "balconies": 1,
        "age_years": 4,
        "furnishing_status": "Semi-Furnished",
        "parking": 1,
    }


@pytest.fixture(scope="session")
def model_available(client) -> bool:
    response = client.get("/api/model/info")
    return bool(response.json().get("model_available"))
