"""Engine / session management.

Works unchanged against SQLite (default, zero-config) and PostgreSQL
(Neon / Supabase / Docker) - only ``DATABASE_URL`` changes.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

_connect_args = {"check_same_thread": False} if settings.is_sqlite else {}

engine = create_engine(
    settings.sqlalchemy_database_uri,
    echo=False,
    future=True,
    pool_pre_ping=True,
    connect_args=_connect_args,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. Used for first-run bootstrap and in tests.

    Production deployments use Alembic migrations
    (``alembic upgrade head``); ``create_all`` is idempotent and safe.
    """
    from app.database.base import Base
    from app import models  # noqa: F401  - ensure models are imported/registered

    Base.metadata.create_all(bind=engine)
