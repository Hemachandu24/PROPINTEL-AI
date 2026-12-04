"""Analytics endpoints backing the dashboard and market explorer."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.api.deps import DbSession
from app.api.deps import get_optional_user
from app.models import Prediction, User
from app.services import model_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", summary="Dashboard overview: dataset, prediction and model statistics")
def overview(db: DbSession, current_user=Depends(get_optional_user)) -> dict:
    """All figures are computed from the database and the loaded dataset.

    Nothing on this endpoint is hard-coded.
    """
    base = model_service.analytics_overview()

    total_predictions = db.scalar(select(func.count()).select_from(Prediction)) or 0
    total_users = db.scalar(select(func.count()).select_from(User)) or 0

    my_predictions = 0
    if current_user is not None:
        my_predictions = (
            db.scalar(
                select(func.count()).select_from(Prediction).where(Prediction.user_id == current_user.id)
            )
            or 0
        )

    # City of the most recent prediction for the "recent activity" widget.
    recent = db.scalars(
        select(Prediction).order_by(Prediction.created_at.desc()).limit(5)
    ).all()

    base["predictions"] = {
        "total_predictions": int(total_predictions),
        "my_predictions": int(my_predictions),
        "recent": [
            {
                "id": r.id,
                "city": r.city,
                "locality": r.locality,
                "area_sqft": r.area_sqft,
                "predicted_price_inr": r.predicted_price_inr,
                "predicted_price_formatted": model_service.format_inr(r.predicted_price_inr),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in recent
        ],
    }
    base["users"] = {"total_users": int(total_users)}
    return base


@router.get("/cities", summary="City-wise and locality-wise price analysis")
def cities() -> dict:
    return model_service.analytics_cities()


@router.get("/price-distribution", summary="Price distribution histogram and property-type breakdown")
def price_distribution() -> dict:
    return model_service.price_distribution()


@router.get("/my-summary", summary="Current user's prediction summary")
def my_summary(db: DbSession, current_user=Depends(get_optional_user)) -> dict:
    if current_user is None:
        return {"authenticated": False, "total_predictions": 0, "by_city": [], "average_price_inr": None}

    rows = db.execute(
        select(
            Prediction.city,
            func.count().label("count"),
            func.avg(Prediction.predicted_price_inr).label("avg_price"),
        )
        .where(Prediction.user_id == current_user.id)
        .group_by(Prediction.city)
        .order_by(func.count().desc())
    ).all()

    total = db.scalar(
        select(func.count()).select_from(Prediction).where(Prediction.user_id == current_user.id)
    ) or 0
    avg_price = db.scalar(
        select(func.avg(Prediction.predicted_price_inr)).where(Prediction.user_id == current_user.id)
    )

    return {
        "authenticated": True,
        "total_predictions": int(total),
        "average_price_inr": float(avg_price) if avg_price else None,
        "average_price_formatted": model_service.format_inr(avg_price) if avg_price else None,
        "by_city": [
            {
                "city": r.city,
                "count": int(r.count),
                "avg_price_inr": float(r.avg_price) if r.avg_price else None,
                "avg_price_formatted": model_service.format_inr(r.avg_price) if r.avg_price else None,
            }
            for r in rows
        ],
    }
