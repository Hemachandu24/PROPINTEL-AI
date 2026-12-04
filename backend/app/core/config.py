"""Application configuration and filesystem paths.

Configuration is environment-driven (12-factor). A ``.env`` file at the
backend root is loaded automatically when present; see ``.env.example``.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py  ->  parents[2] == backend/
BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent

# Insecure development defaults. They exist so the project runs with zero
# configuration locally. A production start REFUSES these values (see the
# validator below), which is what removes the shipped administrator
# credentials from any public deployment.
DEFAULT_JWT_SECRET = "dev-only-insecure-secret-change-me"
DEFAULT_ADMIN_PASSWORD = "Admin@12345"


class Settings(BaseSettings):
    """Runtime settings. Every field can be overridden by an environment variable."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Application ------------------------------------------------------
    app_name: str = "PROPINTEL AI"
    app_description: str = (
        "India Real Estate Price Prediction & Intelligent Property Analytics Platform"
    )
    app_version: str = "1.0.0"
    environment: str = "development"          # development | production | test
    debug: bool = True
    api_prefix: str = "/api"

    # --- Database ---------------------------------------------------------
    # Leave EMPTY to fall back to a local SQLite file (zero-config dev/demo).
    # Set to a PostgreSQL URL for the real deployment, e.g.
    #   postgresql+psycopg://user:password@host:5432/dbname?sslmode=require
    database_url: str = ""

    # --- Authentication ---------------------------------------------------
    jwt_secret_key: str = DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 1 day

    # --- CORS (comma-separated) ------------------------------------------
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Bootstrap admin --------------------------------------------------
    admin_email: str = "admin@propintel.ai"
    admin_password: str = DEFAULT_ADMIN_PASSWORD
    admin_full_name: str = "PROPINTEL Administrator"

    # --- Uploads / limits -------------------------------------------------
    max_upload_mb: int = 25

    # --- Paths ------------------------------------------------------------
    models_dir: str = ""   # default: <repo>/models
    data_dir: str = ""     # default: <repo>/data

    # ------------------------------------------------------------------ #
    @model_validator(mode="after")
    def _reject_insecure_production_defaults(self) -> "Settings":
        """Refuse to boot in production with the shipped development secrets.

        This removes the *default* administrator credentials from any public
        deployment: you must supply ``ADMIN_PASSWORD`` (and ``JWT_SECRET_KEY``)
        as environment variables before ``ENVIRONMENT=production`` will start.
        """
        if self.is_production:
            problems: list[str] = []
            if self.jwt_secret_key == DEFAULT_JWT_SECRET:
                problems.append("JWT_SECRET_KEY is still the development default")
            if self.admin_password == DEFAULT_ADMIN_PASSWORD:
                problems.append("ADMIN_PASSWORD is still the development default")
            if problems:
                raise ValueError(
                    "Refusing to start with ENVIRONMENT=production: "
                    + "; ".join(problems)
                    + ". Set these environment variables to strong, unique "
                    "values before deploying."
                )
        return self

    # ------------------------------------------------------------------ #
    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def models_path(self) -> Path:
        p = Path(self.models_dir) if self.models_dir else REPO_ROOT / "models"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def data_path(self) -> Path:
        p = Path(self.data_dir) if self.data_dir else REPO_ROOT / "data"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def raw_data_path(self) -> Path:
        p = self.data_path / "raw"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def processed_data_path(self) -> Path:
        p = self.data_path / "processed"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def upload_path(self) -> Path:
        p = self.data_path / "uploads"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def sqlalchemy_database_uri(self) -> str:
        """Resolve the SQLAlchemy URL, defaulting to local SQLite."""
        if self.database_url:
            url = self.database_url.strip()
            # Convenience: accept bare postgres:// schemes from providers.
            if url.startswith("postgres://"):
                url = url.replace("postgres://", "postgresql+psycopg://", 1)
            elif url.startswith("postgresql://"):
                url = url.replace("postgresql://", "postgresql+psycopg://", 1)
            return url
        sqlite_file = REPO_ROOT / "propintel.db"
        return f"sqlite:///{sqlite_file.as_posix()}"

    @property
    def is_sqlite(self) -> bool:
        return self.sqlalchemy_database_uri.startswith("sqlite")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
