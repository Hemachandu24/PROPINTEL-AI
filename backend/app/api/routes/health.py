"""Health, readiness and system-status endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import DbSession
from app.core.config import settings
from app.ml import registry

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Liveness / readiness probe")
def health(db: DbSession) -> dict:
    """Application + database + model status. Used by Render health checks."""
    db_status = "unknown"
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:  # noqa: BLE001
        db_status = f"error: {exc.__class__.__name__}"

    meta = registry.current_metadata()
    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "database": db_status,
        "database_engine": "postgresql" if settings.sqlalchemy_database_uri.startswith("postgresql") else "sqlite",
        "model_available": registry.model_is_available(),
        "model_version": meta.get("version") if meta else None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
