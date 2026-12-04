"""PROPINTEL AI - FastAPI application entry point.

Run locally:
    uvicorn app.main:app --reload --port 8000

Interactive API documentation (Swagger UI):  http://localhost:8000/docs
ReDoc:                                       http://localhost:8000/redoc
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.api.routes import api_router
from app.core.config import settings
from app.core.logging import get_logger, setup_logging

logger = get_logger(__name__)


def _seed_admin() -> None:
    """Create the bootstrap administrator account when it does not exist."""
    from app.core.security import hash_password
    from app.database.session import SessionLocal
    from app.models import User, UserProfile

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == settings.admin_email.lower()).first()
        if existing:
            return
        admin = User(
            email=settings.admin_email.lower(),
            hashed_password=hash_password(settings.admin_password),
            full_name=settings.admin_full_name,
            role="admin",
            is_active=True,
        )
        admin.profile = UserProfile()
        db.add(admin)
        db.commit()
        logger.warning(
            "Bootstrap administrator created: %s. Change ADMIN_PASSWORD immediately "
            "in any non-local environment.",
            settings.admin_email,
        )
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.environment)

    from app.database.session import SessionLocal, init_db

    init_db()
    _seed_admin()

    # Reconcile the on-disk model registry with the database tables.
    db = SessionLocal()
    try:
        from app.services import registry_sync

        registry_sync.sync_all(db)
    except Exception as exc:  # noqa: BLE001 - app should still boot
        logger.warning("Registry sync failed at startup: %s", exc)
    finally:
        db.close()

    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=f"{settings.app_name} API",
    description=(
        "REST API for the PROPINTEL AI India real-estate price prediction platform. "
        "Primary algorithm: Multiple Linear Regression."
    ),
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
    expose_headers=["Content-Disposition"],
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.1f}"
    if elapsed_ms > 3000:
        logger.warning("Slow request %s %s took %.0f ms", request.method, request.url.path, elapsed_ms)
    return response


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    logger.warning("ValueError on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An unexpected server error occurred." if settings.is_production else str(exc),
        },
    )


app.include_router(api_router)


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.get("/api", tags=["Health"], summary="API root information")
def api_root() -> dict:
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "description": settings.app_description,
        "primary_algorithm": "Multiple Linear Regression",
        "docs": "/docs",
        "health": f"{settings.api_prefix}/health",
    }
