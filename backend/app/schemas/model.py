"""Machine-learning laboratory schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TrainRequest(BaseModel):
    """Admin request to retrain the model (restricted to the admin role)."""

    promote: bool = Field(
        default=True,
        description="Promote the new version to production if it passes validation.",
    )
    run_comparison: bool = Field(
        default=True,
        description="Also train the academic comparison algorithms on the same split.",
    )
    regenerate_dataset: bool = Field(
        default=False,
        description="Regenerate the synthetic dataset from the documented generator before training.",
    )
    rows: int | None = Field(
        default=None,
        ge=200,
        le=200_000,
        description="Optional row count when regenerating the synthetic dataset.",
    )
