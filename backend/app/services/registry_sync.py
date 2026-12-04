"""Keep the PostgreSQL/SQLite tables in sync with the on-disk model registry.

The model artefacts live in ``models/`` (produced offline by ``ml/train.py``) and
the relational tables live in the database. This module reconciles the two so
that the admin area, dashboards and prediction history always reference real
rows:

* the active dataset  -> ``datasets``
* every model version -> ``model_versions`` + ``model_metrics``
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.ml import registry
from app.models import Dataset, ModelMetric, ModelVersion
from app.services import dataset_service

logger = get_logger(__name__)


def _parse_dt(value) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return datetime.now(timezone.utc)


def sync_dataset(db: Session) -> Dataset | None:
    """Ensure the currently active dataset exists as a ``datasets`` row."""
    try:
        bundle = dataset_service.ensure_dataset()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not load dataset for sync: %s", exc)
        return None

    info = bundle.info
    filename = info.get("filename", "unknown")

    row = db.scalar(select(Dataset).where(Dataset.filename == filename))
    if row is None:
        row = Dataset(
            filename=filename,
            source_tag=info.get("source_tag", "UNKNOWN"),
            source_label=info.get("source_label", "Unknown source"),
            description=info.get("description"),
            dataset_version=int(info.get("version", 1)),
            n_records=int(len(bundle.df)),
            n_columns=int(bundle.df.shape[1]),
            cleaning_report=bundle.cleaning_report,
            column_mapping=info.get("column_mapping"),
            is_active=True,
        )
        db.add(row)
    else:
        row.n_records = int(len(bundle.df))
        row.n_columns = int(bundle.df.shape[1])
        row.cleaning_report = bundle.cleaning_report
        row.is_active = True

    # Exactly one active dataset.
    for other in db.scalars(select(Dataset).where(Dataset.is_active.is_(True))).all():
        if other.filename != filename:
            other.is_active = False

    db.commit()
    db.refresh(row)
    return row


def sync_model_versions(db: Session, dataset: Dataset | None = None) -> list[ModelVersion]:
    """Ensure every on-disk model version has DB rows. Returns all versions."""
    current = registry.read_registry().get("current_version")
    synced: list[ModelVersion] = []

    for entry in registry.list_versions():
        version = int(entry.get("version", 0))
        if version <= 0:
            continue

        row = db.scalar(select(ModelVersion).where(ModelVersion.version == version))
        is_production = current is not None and int(current) == version
        metrics = entry.get("metrics") or {}

        if row is None:
            row = ModelVersion(
                version=version,
                algorithm=entry.get("algorithm", "Multiple Linear Regression"),
                estimator=entry.get("estimator", "LinearRegression"),
                artifact_filename=entry.get("artifact", ""),
                dataset_id=dataset.id if dataset else None,
                is_production=is_production,
                n_samples=entry.get("n_samples"),
                n_train=entry.get("n_train"),
                n_test=entry.get("n_test"),
                training_duration_seconds=entry.get("training_duration_seconds"),
                validation=entry.get("validation"),
                trained_at=_parse_dt(entry.get("trained_at") or entry.get("created_at")),
            )
            db.add(row)
            db.flush()

            cv = entry.get("cross_validation_summary") or {}
            db.add(
                ModelMetric(
                    model_version_id=row.id,
                    mae=float(metrics.get("mae", 0.0)),
                    mse=float(metrics.get("mse", 0.0)),
                    rmse=float(metrics.get("rmse", 0.0)),
                    r2=float(metrics.get("r2", 0.0)),
                    cv_r2_mean=cv.get("r2_mean"),
                    cv_r2_std=cv.get("r2_std"),
                    cv_rmse_mean=cv.get("rmse_mean"),
                )
            )
        else:
            row.is_production = is_production
            if dataset and row.dataset_id is None:
                row.dataset_id = dataset.id

        synced.append(row)

    db.commit()
    for row in synced:
        db.refresh(row)
    return synced


def sync_all(db: Session) -> dict:
    """Full reconciliation, called on application startup."""
    dataset = sync_dataset(db)
    versions = sync_model_versions(db, dataset)
    result = {
        "dataset_id": dataset.id if dataset else None,
        "model_versions": [v.version for v in versions],
        "production_version": registry.read_registry().get("current_version"),
    }
    logger.info(
        "Registry sync complete | active_dataset=%s | versions=%s | production=v%s",
        result["dataset_id"], result["model_versions"], result["production_version"],
    )
    return result
