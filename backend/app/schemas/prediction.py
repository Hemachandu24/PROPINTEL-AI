"""Prediction / comparison schemas.

Only features the trained model actually consumes are accepted; every field is
validated at the API boundary.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PropertyFeatures(BaseModel):
    """The canonical property feature set (optional fields may be omitted)."""

    city: str = Field(min_length=1, max_length=100, description="City name, e.g. Bengaluru")
    locality: str | None = Field(default=None, max_length=150)
    property_type: str | None = Field(default=None, max_length=80)
    area_sqft: float = Field(gt=0, le=100_000, description="Built-up area in square feet")
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    bathrooms: int | None = Field(default=None, ge=0, le=20)
    balconies: int | None = Field(default=None, ge=0, le=10)
    age_years: int | None = Field(default=None, ge=0, le=100)
    furnishing_status: str | None = Field(default=None, max_length=50)
    parking: int | None = Field(default=None, ge=0, le=10)


class PredictionRequest(PropertyFeatures):
    """A single valuation request."""

    save: bool = Field(
        default=True,
        description="Persist to prediction history (only honoured for authenticated users).",
    )


class CompareItem(PropertyFeatures):
    label: str | None = Field(default=None, max_length=60)


class CompareRequest(BaseModel):
    properties: list[CompareItem] = Field(min_length=2, max_length=3)


class ModelSummary(BaseModel):
    name: str
    estimator: str | None = None
    version: int | None = None
    trained_at: str | None = None
    r2: float | None = None
    rmse: float | None = None
    mae: float | None = None


class PredictionResponse(BaseModel):
    """Result of a real model inference."""

    prediction_id: int | None = None
    predicted_price_inr: float
    predicted_price_formatted: str
    price_per_sqft_inr: float | None = None
    price_per_sqft_formatted: str | None = None
    input_features: dict
    model: ModelSummary | dict
    metrics: dict = {}
    data_source: str
    predicted_at: datetime | str
    disclaimer: str


class PredictionRecord(BaseModel):
    """A stored prediction history row."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    city: str
    locality: str | None = None
    property_type: str | None = None
    area_sqft: float
    bedrooms: int | None = None
    bathrooms: int | None = None
    balconies: int | None = None
    age_years: int | None = None
    furnishing_status: str | None = None
    parking: int | None = None
    predicted_price_inr: float
    price_per_sqft_inr: float | None = None
    model_name: str
    model_version_label: str | None = None
    created_at: datetime


class PredictionListResponse(BaseModel):
    items: list[PredictionRecord]
    total: int
    page: int
    page_size: int
    total_pages: int
