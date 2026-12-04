"""Dataset explorer and dataset-management endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile, status

from app.api.deps import AdminUser, DbSession
from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.auth import MessageResponse
from app.services import audit_service, dataset_service, registry_sync

router = APIRouter(prefix="/dataset", tags=["Dataset"])
logger = get_logger(__name__)


@router.get("", summary="Paginated, filterable dataset rows")
def get_dataset(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
    search: str | None = Query(None, max_length=120),
    city: str | None = Query(None),
    locality: str | None = Query(None),
    property_type: str | None = Query(None),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
) -> dict:
    return dataset_service.dataset_rows(
        page=page,
        page_size=page_size,
        search=search,
        city=city,
        locality=locality,
        property_type=property_type,
        min_price=min_price,
        max_price=max_price,
    )


@router.get("/summary", summary="Dataset information, columns, missing/duplicate statistics")
def get_summary() -> dict:
    return dataset_service.dataset_summary()


@router.get("/options", summary="Distinct filter values present in the dataset")
def get_options() -> dict:
    return dataset_service.filter_options()


@router.post("/validate", summary="Validate an uploaded CSV before activating it (admin)")
async def validate_upload(
    current_admin: AdminUser,
    file: UploadFile = File(...),
    column_mapping: str | None = Form(default=None),
) -> dict:
    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.max_upload_mb} MB limit.",
        )
    mapping = _parse_mapping(column_mapping)
    return dataset_service.validate_upload(content, file.filename or "upload.csv", mapping)


@router.post("/upload", response_model=MessageResponse, summary="Upload and activate a dataset (admin)")
async def upload_dataset(
    db: DbSession,
    request: Request,
    current_admin: AdminUser,
    file: UploadFile = File(...),
    column_mapping: str | None = Form(default=None),
    activate: bool = Form(default=True),
) -> MessageResponse:
    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.max_upload_mb} MB limit.",
        )

    mapping = _parse_mapping(column_mapping)
    filename = file.filename or "upload.csv"

    validation = dataset_service.validate_upload(content, filename, mapping)
    if not validation["valid"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Dataset validation failed.", "errors": validation["errors"]},
        )

    if not activate:
        dataset_service.load_uploaded_file(content, filename, mapping)
        return MessageResponse(
            message="File validated and stored. It is not active yet.",
            detail="Train the model from the ML Laboratory to use it.",
        )

    try:
        bundle = dataset_service.activate_uploaded_dataset(content, filename, mapping)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    model_dataset = registry_sync.sync_dataset(db)
    audit_service.record(
        db, action="dataset.uploaded", user=current_admin, resource="dataset",
        resource_id=model_dataset.id if model_dataset else None,
        detail={
            "filename": bundle.info["filename"],
            "records": bundle.info["records_final"],
            "column_mapping": mapping,
        },
        ip_address=request.client.host if request.client else None,
    )
    return MessageResponse(
        message="Dataset activated successfully.",
        detail=(
            f"{bundle.info['records_final']} usable records loaded from "
            f"'{bundle.info['filename']}'. Retrain the model to use this dataset."
        ),
    )


def _parse_mapping(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        logger.warning("Ignoring unparsable column_mapping form field.")
        return None
