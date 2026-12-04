"""Administrator-only endpoints: user management, overview, audit trail."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.api.deps import AdminUser, DbSession
from app.api.serializers import serialize_user
from app.models import (
    AuditLog,
    Dataset,
    ModelVersion,
    Prediction,
    TrainingJob,
    User,
)
from app.schemas.admin import AdminUserOut, UserAdminUpdate
from app.services import audit_service, model_service

router = APIRouter(prefix="/admin", tags=["Admin"])


# --------------------------------------------------------------------------
# Users
# --------------------------------------------------------------------------

@router.get("/users", summary="List all users (admin only)")
def list_users(
    db: DbSession,
    current_admin: AdminUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None, max_length=120),
) -> dict:
    conditions = []
    if search:
        needle = f"%{search.lower()}%"
        conditions.append(
            func.lower(User.email).like(needle) | func.lower(User.full_name).like(needle)
        )

    total = db.scalar(select(func.count()).select_from(User).where(*conditions)) or 0
    rows = db.scalars(
        select(User).where(*conditions).order_by(User.created_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).all()

    return {
        "items": [AdminUserOut.model_validate(u).model_dump() for u in rows],
        "total": int(total),
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (int(total) + page_size - 1) // page_size),
    }


@router.patch("/users/{user_id}", summary="Update a user's role or active status (admin only)")
def update_user(
    user_id: int, payload: UserAdminUpdate, db: DbSession, current_admin: AdminUser
) -> AdminUserOut:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if user.id == current_admin.id:
        if payload.is_active is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot deactivate your own account.",
            )
        if payload.role == "user":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot remove your own administrator role.",
            )

    changed: dict = {}
    if payload.role is not None and payload.role != user.role:
        user.role = payload.role
        changed["role"] = payload.role
    if payload.is_active is not None and payload.is_active != user.is_active:
        user.is_active = payload.is_active
        changed["is_active"] = payload.is_active

    db.commit()
    db.refresh(user)

    if changed:
        audit_service.record(
            db, action="admin.user_updated", user=current_admin, resource="user",
            resource_id=user.id, detail=changed,
        )
    return AdminUserOut.model_validate(user)


# --------------------------------------------------------------------------
# Overview
# --------------------------------------------------------------------------

@router.get("/overview", summary="Administrative overview of the whole system")
def admin_overview(db: DbSession, current_admin: AdminUser) -> dict:
    total_users = db.scalar(select(func.count()).select_from(User)) or 0
    active_users = db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(True))) or 0
    admins = db.scalar(select(func.count()).select_from(User).where(User.role == "admin")) or 0
    total_predictions = db.scalar(select(func.count()).select_from(Prediction)) or 0
    avg_predicted = db.scalar(select(func.avg(Prediction.predicted_price_inr)))
    datasets = db.scalar(select(func.count()).select_from(Dataset)) or 0
    model_versions = db.scalar(select(func.count()).select_from(ModelVersion)) or 0
    training_jobs = db.scalar(select(func.count()).select_from(TrainingJob)) or 0
    failed_jobs = db.scalar(
        select(func.count()).select_from(TrainingJob).where(TrainingJob.status == "failed")
    ) or 0

    active_dataset = db.scalar(select(Dataset).where(Dataset.is_active.is_(True)))
    production_model = db.scalar(select(ModelVersion).where(ModelVersion.is_production.is_(True)))

    top_cities = db.execute(
        select(Prediction.city, func.count().label("count"))
        .group_by(Prediction.city).order_by(func.count().desc()).limit(5)
    ).all()

    recent_jobs = db.scalars(
        select(TrainingJob).order_by(TrainingJob.created_at.desc()).limit(5)
    ).all()

    return {
        "users": {
            "total": int(total_users),
            "active": int(active_users),
            "admins": int(admins),
            "standard": int(total_users - admins),
        },
        "predictions": {
            "total": int(total_predictions),
            "average_predicted_price_inr": float(avg_predicted) if avg_predicted else None,
            "average_predicted_price_formatted": model_service.format_inr(avg_predicted) if avg_predicted else None,
            "top_cities": [{"city": r.city, "count": int(r.count)} for r in top_cities],
        },
        "dataset": {
            "count": int(datasets),
            "active": {
                "id": active_dataset.id,
                "filename": active_dataset.filename,
                "source_label": active_dataset.source_label,
                "source_tag": active_dataset.source_tag,
                "n_records": active_dataset.n_records,
                "n_columns": active_dataset.n_columns,
            } if active_dataset else None,
        },
        "models": {
            "versions": int(model_versions),
            "production": {
                "version": production_model.version,
                "algorithm": production_model.algorithm,
                "trained_at": production_model.trained_at.isoformat() if production_model.trained_at else None,
                "r2": production_model.metrics.r2 if production_model.metrics else None,
            } if production_model else None,
        },
        "training": {
            "total_jobs": int(training_jobs),
            "failed_jobs": int(failed_jobs),
            "recent": [
                {
                    "id": j.id,
                    "status": j.status,
                    "triggered_by": j.triggered_by_label,
                    "started_at": j.started_at.isoformat() if j.started_at else None,
                    "finished_at": j.finished_at.isoformat() if j.finished_at else None,
                    "error": j.error_message,
                }
                for j in recent_jobs
            ],
        },
        "health": {
            "status": "ok",
            "model_available": model_service.registry.model_is_available(),
        },
    }


@router.get("/audit-logs", summary="Recent audit-trail entries (admin only)")
def audit_logs_list(
    db: DbSession,
    current_admin: AdminUser,
    limit: int = Query(50, ge=1, le=200),
    action: str | None = Query(None),
) -> dict:
    conditions = []
    if action:
        conditions.append(AuditLog.action == action)

    rows = db.scalars(
        select(AuditLog).where(*conditions).order_by(AuditLog.created_at.desc()).limit(limit)
    ).all()

    return {
        "items": [
            {
                "id": r.id,
                "action": r.action,
                "resource": r.resource,
                "resource_id": r.resource_id,
                "detail": r.detail,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "user_email": (db.get(User, r.user_id).email if r.user_id else None),
            }
            for r in rows
        ]
    }


@router.get("/audit-actions", summary="Distinct audit actions for filtering (admin only)")
def audit_actions(db: DbSession, current_admin: AdminUser) -> dict:
    rows = db.execute(select(AuditLog.action).distinct().order_by(AuditLog.action)).scalars().all()
    return {"actions": list(rows)}


@router.get("/users/{user_id}", summary="Admin detail view of a single user")
def admin_user_detail(user_id: int, db: DbSession, current_admin: AdminUser) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    predictions = db.scalars(
        select(Prediction).where(Prediction.user_id == user_id)
        .order_by(Prediction.created_at.desc()).limit(20)
    ).all()

    return {
        "user": serialize_user(user).model_dump(),
        "prediction_count": db.scalar(
            select(func.count()).select_from(Prediction).where(Prediction.user_id == user_id)
        ) or 0,
        "recent_predictions": [
            {
                "id": p.id,
                "city": p.city,
                "area_sqft": p.area_sqft,
                "predicted_price_inr": p.predicted_price_inr,
                "predicted_price_formatted": model_service.format_inr(p.predicted_price_inr),
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in predictions
        ],
    }
