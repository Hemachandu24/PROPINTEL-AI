"""Aggregate all API routers under the configured prefix (``/api``)."""

from fastapi import APIRouter

from app.api.routes import (
    admin,
    analytics,
    auth,
    dataset,
    health,
    model,
    predictions,
    reports,
)
from app.core.config import settings

api_router = APIRouter(prefix=settings.api_prefix)

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(predictions.router)
api_router.include_router(dataset.router)
api_router.include_router(model.router)
api_router.include_router(analytics.router)
api_router.include_router(reports.router)
api_router.include_router(admin.router)
