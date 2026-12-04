"""Machine-Learning Laboratory endpoints (inspection + admin retraining)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, status

from app.api.deps import AdminUser, DbSession
from app.core.logging import get_logger
from app.ml.registry import ModelNotFoundError, current_metadata
from app.schemas.model import TrainRequest
from app.services import audit_service, dataset_service, model_service, registry_sync

router = APIRouter(prefix="/model", tags=["Machine Learning"])
logger = get_logger(__name__)


@router.get("/info", summary="Production model metadata")
def model_info() -> dict:
    return model_service.model_info()


@router.get("/metrics", summary="Evaluation metrics, coefficients and residuals")
def model_metrics() -> dict:
    try:
        return model_service.model_metrics()
    except ModelNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No trained model is available yet. Train one from the ML Laboratory.",
        ) from exc


@router.get("/history", summary="All registered model versions")
def model_history() -> dict:
    current = current_metadata()
    return {
        "versions": model_service.model_history(),
        "current_version": current.get("version") if current else None,
    }


@router.get("/features", summary="Feature/target configuration used by the model")
def model_features() -> dict:
    meta = current_metadata()
    return {
        "target": "price_inr",
        "numeric_features": meta.get("numeric_features", []) if meta else [],
        "categorical_features": meta.get("categorical_features", []) if meta else [],
        "algorithm": meta.get("algorithm") if meta else "Multiple Linear Regression",
        "model_available": meta is not None,
    }


@router.get("/plots", summary="Chart-ready evaluation data (actual vs predicted, residuals)")
def model_plots() -> dict:
    try:
        metrics = model_service.model_metrics()
    except ModelNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No trained model is available yet.",
        ) from exc
    return {
        "residuals": metrics.get("residuals", []),
        "coefficients": metrics.get("coefficients", []),
        "comparison": metrics.get("comparison", []),
        "cross_validation": metrics.get("cross_validation", {}),
        "intercept": metrics.get("intercept"),
    }


@router.post("/train", summary="Retrain the model (administrators only)")
def train_model(payload: TrainRequest, db: DbSession, request: Request, current_admin: AdminUser) -> dict:
    """Retrain, validate, persist and (optionally) promote a new model version.

    The production model is only replaced when the candidate clears the
    validation gate in ``model_service.validate_candidate``.
    """
    from app.models import TrainingJob  # local import keeps module import light

    job = TrainingJob(
        status="running",
        triggered_by_id=current_admin.id,
        triggered_by_label=current_admin.email,
        started_at=datetime.now(timezone.utc),
        detail={"promote": payload.promote, "run_comparison": payload.run_comparison},
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        if payload.regenerate_dataset:
            dataset_service.build_synthetic_dataset(n_rows=payload.rows or 6000)

        result = model_service.run_training(
            triggered_by=current_admin.email,
            promote=payload.promote,
            run_comparison=payload.run_comparison,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Model training failed")
        job.status = "failed"
        job.error_message = str(exc)
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        audit_service.record(
            db, action="model.train_failed", user=current_admin, resource="model",
            detail={"error": str(exc)},
            ip_address=request.client.host if request.client else None,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model training failed: {exc}",
        ) from exc

    dataset_row = registry_sync.sync_dataset(db)
    versions = registry_sync.sync_model_versions(db, dataset_row)
    version_row = next((v for v in versions if v.version == result["version"]), None)

    job.status = "completed"
    job.finished_at = datetime.now(timezone.utc)
    job.model_version_id = version_row.id if version_row else None
    job.dataset_id = dataset_row.id if dataset_row else None
    job.detail = {
        **(job.detail or {}),
        "metrics": result["metrics"],
        "promoted": result.get("promoted"),
        "validation": result.get("validation"),
    }
    db.commit()

    audit_service.record(
        db, action="model.trained", user=current_admin, resource="model",
        resource_id=result["version"],
        detail={
            "r2": result["metrics"]["r2"],
            "promoted": result.get("promoted"),
            "duration_seconds": result.get("training_duration_seconds"),
        },
        ip_address=request.client.host if request.client else None,
    )

    return {
        "job_id": job.id,
        "version": result["version"],
        "promoted": result.get("promoted"),
        "metrics": result["metrics"],
        "cross_validation": result.get("cross_validation", {}),
        "comparison": result.get("comparison", []),
        "validation": result.get("validation"),
        "training_duration_seconds": result.get("training_duration_seconds"),
        "n_train": result.get("n_train"),
        "n_test": result.get("n_test"),
        "numeric_features": result.get("numeric_features", []),
        "categorical_features": result.get("categorical_features", []),
        "message": (
            "Model trained and promoted to production."
            if result.get("promoted")
            else "Model trained but NOT promoted: " + "; ".join(result.get("promotion_blocked_reason") or [])
        ),
    }
