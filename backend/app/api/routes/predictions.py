"""Prediction, comparison and prediction-history endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request, status
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.core.logging import get_logger
from app.ml.registry import ModelNotFoundError
from app.models import ModelVersion, Prediction
from app.schemas.prediction import (
    CompareRequest,
    PredictionListResponse,
    PredictionRecord,
    PredictionRequest,
    PredictionResponse,
)
from app.services import audit_service, model_service

router = APIRouter(tags=["Prediction"])
logger = get_logger(__name__)

MODEL_MISSING_DETAIL = (
    "No trained model is available. An administrator must train the model from the "
    "Machine-Learning Laboratory (or run `python ml/train.py`)."
)


def _current_model_version_id(db: DbSession) -> int | None:
    """Resolve the DB row id of the production model version (if registered)."""
    meta = model_service.registry.current_metadata()
    if not meta:
        return None
    row = db.scalar(select(ModelVersion).where(ModelVersion.version == int(meta["version"])))
    return row.id if row else None


@router.post(
    "/predict",
    response_model=PredictionResponse,
    summary="Predict the price of a property",
)
def predict(
    payload: PredictionRequest,
    db: DbSession,
    request: Request,
    current_user: OptionalUser = None,
) -> PredictionResponse:
    """Run the real trained pipeline. Authenticated users get history saved."""
    data = payload.model_dump(exclude={"save"})
    try:
        result = model_service.predict_property(data)
    except ModelNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=MODEL_MISSING_DETAIL) from exc

    prediction_id = None
    if current_user is not None and payload.save:
        try:
            version_id = _current_model_version_id(db)
            row = Prediction(
                user_id=current_user.id,
                city=payload.city,
                locality=payload.locality,
                property_type=payload.property_type,
                area_sqft=payload.area_sqft,
                bedrooms=payload.bedrooms,
                bathrooms=payload.bathrooms,
                balconies=payload.balconies,
                age_years=payload.age_years,
                furnishing_status=payload.furnishing_status,
                parking=payload.parking,
                predicted_price_inr=result["predicted_price_inr"],
                price_per_sqft_inr=result["price_per_sqft_inr"],
                model_version_id=version_id,
                model_name=result["model"]["name"],
                model_version_label=str(result["model"].get("version")),
            )
            db.add(row)
            db.commit()
            db.refresh(row)
            prediction_id = row.id
            audit_service.record(
                db, action="prediction.created", user=current_user, resource="prediction",
                resource_id=row.id, detail={"city": payload.city, "area_sqft": payload.area_sqft},
            )
        except Exception as exc:  # noqa: BLE001 - never lose a successful prediction
            db.rollback()
            logger.warning("Could not persist prediction: %s", exc)

    result["prediction_id"] = prediction_id
    return PredictionResponse(**result)


@router.post("/compare", summary="Compare up to three properties")
def compare(payload: CompareRequest, db: DbSession) -> dict:
    # ``label`` is retained so the comparison response can reference each property.
    items = [item.model_dump() for item in payload.properties]
    try:
        return model_service.compare_properties(items)
    except ModelNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=MODEL_MISSING_DETAIL) from exc


@router.get(
    "/predictions",
    response_model=PredictionListResponse,
    summary="List the current user's prediction history",
)
def list_predictions(
    db: DbSession,
    current_user: CurrentUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    city: str | None = Query(None),
    search: str | None = Query(None, max_length=120),
) -> PredictionListResponse:
    conditions = [Prediction.user_id == current_user.id]

    if city:
        conditions.append(Prediction.city == city)
    if search:
        needle = f"%{search.lower()}%"
        conditions.append(
            func.lower(Prediction.city).like(needle)
            | func.lower(func.coalesce(Prediction.locality, "")).like(needle)
            | func.lower(func.coalesce(Prediction.property_type, "")).like(needle)
        )

    total = db.scalar(select(func.count()).select_from(Prediction).where(*conditions)) or 0
    rows = db.scalars(
        select(Prediction)
        .where(*conditions)
        .order_by(Prediction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return PredictionListResponse(
        items=[PredictionRecord.model_validate(r) for r in rows],
        total=int(total),
        page=page,
        page_size=page_size,
        total_pages=max(1, (int(total) + page_size - 1) // page_size),
    )


@router.get("/predictions/{prediction_id}", response_model=PredictionRecord, summary="Get a prediction")
def get_prediction(prediction_id: int, db: DbSession, current_user: CurrentUser) -> PredictionRecord:
    row = db.get(Prediction, prediction_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction not found.")
    if row.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this prediction.",
        )
    return PredictionRecord.model_validate(row)


@router.delete(
    "/predictions/{prediction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete one of the current user's predictions",
)
def delete_prediction(prediction_id: int, db: DbSession, current_user: CurrentUser) -> None:
    row = db.get(Prediction, prediction_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction not found.")
    if row.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own predictions.",
        )
    db.delete(row)
    db.commit()
    audit_service.record(
        db, action="prediction.deleted", user=current_user, resource="prediction",
        resource_id=prediction_id,
    )
