"""PDF valuation report endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import Response

from app.api.deps import CurrentUser, DbSession
from app.core.logging import get_logger
from app.models import ModelVersion, Prediction
from app.services import audit_service, report_service

router = APIRouter(prefix="/reports", tags=["Reports"])
logger = get_logger(__name__)


@router.get(
    "/prediction/{prediction_id}",
    summary="Download a prediction as a branded PDF valuation report",
    response_class=Response,
)
def prediction_report(prediction_id: int, db: DbSession, current_user: CurrentUser) -> Response:
    row = db.get(Prediction, prediction_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction not found.")
    if row.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this prediction.",
        )

    # Attach real model metadata for the report body.
    model_meta: dict = {}
    if row.model_version_id:
        version_row = db.get(ModelVersion, row.model_version_id)
        if version_row is not None:
            model_meta = {
                "name": version_row.algorithm,
                "version": version_row.version,
                "trained_at": version_row.trained_at.isoformat() if version_row.trained_at else None,
            }
            metrics_row = version_row.metrics
            if metrics_row is not None:
                model_meta.update(
                    {"r2": metrics_row.r2, "mae": metrics_row.mae, "rmse": metrics_row.rmse}
                )

    payload = {
        "id": row.id,
        "city": row.city,
        "locality": row.locality,
        "property_type": row.property_type,
        "area_sqft": row.area_sqft,
        "bedrooms": row.bedrooms,
        "bathrooms": row.bathrooms,
        "balconies": row.balconies,
        "age_years": row.age_years,
        "furnishing_status": row.furnishing_status,
        "parking": row.parking,
        "predicted_price_inr": row.predicted_price_inr,
        "price_per_sqft_inr": row.price_per_sqft_inr,
        "model_name": row.model_name,
        "model_version_label": row.model_version_label,
        "model": model_meta,
        "metrics": {k: model_meta.get(k) for k in ("mae", "rmse", "r2") if model_meta.get(k) is not None},
        "predicted_at": row.created_at.isoformat() if row.created_at else None,
        "data_source": "See data/processed/dataset_info.json for dataset provenance",
    }

    pdf_bytes = report_service.build_prediction_report(payload)

    audit_service.record(
        db, action="report.downloaded", user=current_user, resource="prediction",
        resource_id=prediction_id, detail={"format": "pdf", "bytes": len(pdf_bytes)},
    )

    filename = f"propintel-valuation-{row.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )
