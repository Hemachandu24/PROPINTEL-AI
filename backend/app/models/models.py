"""SQLAlchemy ORM models - the PROPINTEL AI relational schema.

Tables
------
users, user_profiles, predictions, datasets, model_versions,
model_metrics, training_jobs, audit_logs

Design notes
------------
* Passwords are stored only as Argon2 hashes (never plain text).
* Predictions store the *inputs* and the *result*, never dataset contents.
* Every table carries timestamps; hot query paths are indexed.
* ``JSON`` columns work identically on SQLite and PostgreSQL.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, PKMixin, TimestampMixin

USER_ROLES = ("admin", "user")
TRAINING_STATUSES = ("queued", "running", "completed", "failed")


# --------------------------------------------------------------------------
# 1. users
# --------------------------------------------------------------------------

class User(Base, PKMixin, TimestampMixin):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'user')", name="ck_users_role"),
    )

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="user", nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    profile: Mapped["UserProfile"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


# --------------------------------------------------------------------------
# 2. user_profiles
# --------------------------------------------------------------------------

class UserProfile(Base, PKMixin, TimestampMixin):
    __tablename__ = "user_profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    preferences: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    user: Mapped[User] = relationship(back_populates="profile")


# --------------------------------------------------------------------------
# 3. predictions
# --------------------------------------------------------------------------

class Prediction(Base, PKMixin, TimestampMixin):
    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_predictions_user_created", "user_id", "created_at"),
        Index("ix_predictions_city", "city"),
    )

    # Nullable: guests may generate a valuation without an account; only
    # authenticated users get a saved history entry.
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )

    # --- Input features (mirror the canonical schema) --------------------
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    locality: Mapped[str | None] = mapped_column(String(150), nullable=True)
    property_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    area_sqft: Mapped[float] = mapped_column(Float, nullable=False)
    bedrooms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bathrooms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    balconies: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    furnishing_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    parking: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # --- Result ----------------------------------------------------------
    predicted_price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    price_per_sqft_inr: Mapped[float | None] = mapped_column(Float, nullable=True)

    # --- Model provenance -------------------------------------------------
    model_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True
    )
    model_name: Mapped[str] = mapped_column(String(80), default="Multiple Linear Regression")
    model_version_label: Mapped[str | None] = mapped_column(String(40), nullable=True)

    user: Mapped[User | None] = relationship(back_populates="predictions")
    model_version: Mapped["ModelVersion | None"] = relationship(back_populates="predictions")


# --------------------------------------------------------------------------
# 4. datasets
# --------------------------------------------------------------------------

class Dataset(Base, PKMixin, TimestampMixin):
    __tablename__ = "datasets"

    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_tag: Mapped[str] = mapped_column(String(40), default="SYNTHETIC", nullable=False)
    source_label: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    dataset_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    n_records: Mapped[int] = mapped_column(Integer, nullable=False)
    n_columns: Mapped[int] = mapped_column(Integer, nullable=False)
    cleaning_report: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    column_mapping: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    uploaded_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    model_versions: Mapped[list["ModelVersion"]] = relationship(back_populates="dataset")


# --------------------------------------------------------------------------
# 5. model_versions
# --------------------------------------------------------------------------

class ModelVersion(Base, PKMixin, TimestampMixin):
    __tablename__ = "model_versions"

    version: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    estimator: Mapped[str] = mapped_column(String(80), nullable=False)
    artifact_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    dataset_id: Mapped[int | None] = mapped_column(
        ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True
    )
    is_production: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    n_samples: Mapped[int | None] = mapped_column(Integer, nullable=True)
    n_train: Mapped[int | None] = mapped_column(Integer, nullable=True)
    n_test: Mapped[int | None] = mapped_column(Integer, nullable=True)
    training_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    validation: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    triggered_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    dataset: Mapped[Dataset | None] = relationship(back_populates="model_versions")
    metrics: Mapped["ModelMetric | None"] = relationship(
        back_populates="model_version", uselist=False, cascade="all, delete-orphan"
    )
    predictions: Mapped[list[Prediction]] = relationship(back_populates="model_version")


# --------------------------------------------------------------------------
# 6. model_metrics
# --------------------------------------------------------------------------

class ModelMetric(Base, PKMixin, TimestampMixin):
    __tablename__ = "model_metrics"

    model_version_id: Mapped[int] = mapped_column(
        ForeignKey("model_versions.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    mae: Mapped[float] = mapped_column(Float, nullable=False)
    mse: Mapped[float] = mapped_column(Float, nullable=False)
    rmse: Mapped[float] = mapped_column(Float, nullable=False)
    r2: Mapped[float] = mapped_column(Float, nullable=False)
    cv_r2_mean: Mapped[float | None] = mapped_column(Float, nullable=True)
    cv_r2_std: Mapped[float | None] = mapped_column(Float, nullable=True)
    cv_rmse_mean: Mapped[float | None] = mapped_column(Float, nullable=True)
    cv_rmse_std: Mapped[float | None] = mapped_column(Float, nullable=True)
    comparison: Mapped[list | None] = mapped_column(JSON, nullable=True)
    intercept: Mapped[float | None] = mapped_column(Float, nullable=True)
    coefficients: Mapped[list | None] = mapped_column(JSON, nullable=True)

    model_version: Mapped[ModelVersion] = relationship(back_populates="metrics")


# --------------------------------------------------------------------------
# 7. training_jobs
# --------------------------------------------------------------------------

class TrainingJob(Base, PKMixin, TimestampMixin):
    __tablename__ = "training_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')",
            name="ck_training_jobs_status",
        ),
    )

    status: Mapped[str] = mapped_column(String(20), default="queued", nullable=False, index=True)
    triggered_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    model_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True
    )
    dataset_id: Mapped[int | None] = mapped_column(
        ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True
    )
    triggered_by_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)


# --------------------------------------------------------------------------
# 8. audit_logs
# --------------------------------------------------------------------------

class AuditLog(Base, PKMixin, TimestampMixin):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_user_created", "user_id", "created_at"),)

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource: Mapped[str | None] = mapped_column(String(80), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
