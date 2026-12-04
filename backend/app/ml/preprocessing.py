"""Data cleaning / preprocessing pipeline for PROPINTEL AI.

The same functions are used by:

* ``ml/train.py``                     - offline academic training script
* ``app.api.routes.model``            - admin retraining endpoint
* ``app.api.routes.dataset``          - upload validation & cleaning summary

Every transformation applied to a dataset is recorded in a
:class:`CleaningReport` so the UI can display an auditable summary.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from app.ml.schema import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
    apply_column_mapping,
    resolve_column_mapping,
)

#: Valid-area / valid-price sanity bounds (documented assumptions).
MIN_AREA_SQFT = 100
MAX_AREA_SQFT = 20_000
MIN_PRICE_INR = 100_000
MAX_PRICE_INR = 2_000_000_000


@dataclass
class CleaningReport:
    """Auditable record of every cleaning operation applied."""

    rows_input: int = 0
    rows_output: int = 0
    duplicates_removed: int = 0
    rows_dropped_missing_required: int = 0
    rows_dropped_invalid_area: int = 0
    rows_dropped_invalid_price: int = 0
    outliers_removed: int = 0
    missing_values_filled: dict[str, int] = field(default_factory=dict)
    column_mapping: dict[str, str] = field(default_factory=dict)
    numeric_features_used: list[str] = field(default_factory=list)
    categorical_features_used: list[str] = field(default_factory=list)
    detected_source_tags: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------
# Cleaning
# --------------------------------------------------------------------------

def clean_dataframe(
    df: pd.DataFrame,
    column_mapping: dict[str, str] | None = None,
    remove_outliers: bool = True,
) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean a raw dataframe into the canonical, model-ready schema."""
    report = CleaningReport(rows_input=len(df))

    # 1. Flexible column mapping -------------------------------------------------
    mapping = column_mapping or resolve_column_mapping(df.columns)
    required_missing = [c for c in ("city", "area_sqft", TARGET_COLUMN) if c not in mapping]
    if required_missing:
        raise ValueError(
            "Could not identify required column(s): "
            + ", ".join(required_missing)
            + ". Provide an explicit column mapping."
        )
    report.column_mapping = dict(mapping)

    if "data_source" in df.columns:
        report.detected_source_tags = sorted(df["data_source"].dropna().unique().tolist())

    work = apply_column_mapping(df, mapping).copy()

    # 2. Strip / normalise categorical text --------------------------------------
    for col in CATEGORICAL_FEATURES:
        work[col] = (
            work[col].astype("string").str.strip().replace({"": pd.NA, "nan": pd.NA})
        )

    # 3. Coerce numerics ---------------------------------------------------------
    numeric_cols = NUMERIC_FEATURES + [TARGET_COLUMN]
    for col in numeric_cols:
        work[col] = pd.to_numeric(work[col], errors="coerce")

    # 4. Duplicate removal -------------------------------------------------------
    before = len(work)
    work = work.drop_duplicates()
    report.duplicates_removed = before - len(work)

    # 5. Drop rows missing genuinely required values ----------------------------
    before = len(work)
    work = work.dropna(subset=["city", "area_sqft", TARGET_COLUMN])
    report.rows_dropped_missing_required = before - len(work)

    # 6. Validate area / price ranges -------------------------------------------
    before = len(work)
    work = work[(work["area_sqft"] > 0) & work["area_sqft"].notna()]
    report.rows_dropped_invalid_area = before - len(work)

    before = len(work)
    work = work[work[TARGET_COLUMN] > 0]
    report.rows_dropped_invalid_price = before - len(work)

    # 7. Outlier removal (IQR fence on area and price) --------------------------
    if remove_outliers and len(work) > 50:
        before = len(work)
        area_lo, area_hi = _iqr_bounds(work["area_sqft"])
        price_lo, price_hi = _iqr_bounds(work[TARGET_COLUMN])
        work = work[
            work["area_sqft"].between(max(area_lo, MIN_AREA_SQFT), min(area_hi, MAX_AREA_SQFT))
            & work[TARGET_COLUMN].between(price_lo, price_hi)
        ]
        report.outliers_removed = before - len(work)
        report.notes.append(
            "Outliers removed using 1.5xIQR fences on area_sqft and price_inr."
        )

    # 8. Record remaining missing values that the imputer will handle -----------
    for col in NUMERIC_FEATURES + CATEGORICAL_FEATURES:
        n_missing = int(work[col].isna().sum())
        if n_missing:
            report.missing_values_filled[col] = n_missing

    # 9. Feature availability ----------------------------------------------------
    report.numeric_features_used = [
        c for c in NUMERIC_FEATURES if c in work.columns and work[c].notna().any()
    ]
    report.categorical_features_used = [
        c for c in CATEGORICAL_FEATURES if c in work.columns and work[c].notna().any()
    ]

    work = work.reset_index(drop=True)
    report.rows_output = len(work)
    report.notes.append(
        "Categorical blanks imputed with the most frequent value; numerical "
        "blanks imputed with the median inside the scikit-learn Pipeline."
    )
    return work, report


def _iqr_bounds(series: pd.Series) -> tuple[float, float]:
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    return float(q1 - 1.5 * iqr), float(q3 + 1.5 * iqr)


# --------------------------------------------------------------------------
# Scikit-learn preprocessing
# --------------------------------------------------------------------------

def build_preprocessor(
    numeric_features: list[str],
    categorical_features: list[str],
) -> ColumnTransformer:
    """Build the ColumnTransformer used by every model.

    Design decision - numerical features are deliberately **not** standardised:

    * Ordinary Least Squares (the primary model) is scale-invariant.
    * Keeping original units makes the regression coefficients directly
      interpretable as "INR of price change per unit of feature", which the
      Machine-Learning Laboratory displays to the user.

    Catches unseen categories at prediction time via ``handle_unknown="ignore"``.
    """
    transformers = []
    if numeric_features:
        transformers.append(
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric_features)
        )
    if categorical_features:
        transformers.append(
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                categorical_features,
            )
        )
    return ColumnTransformer(transformers=transformers, remainder="drop")


def available_features(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Return the (numeric, categorical) feature lists actually usable for ``df``."""
    numeric = [
        c for c in NUMERIC_FEATURES
        if c in df.columns and pd.to_numeric(df[c], errors="coerce").notna().any()
    ]
    categorical = [
        c for c in CATEGORICAL_FEATURES
        if c in df.columns and df[c].notna().any() and df[c].nunique(dropna=True) > 1
    ]
    return numeric, categorical


def build_feature_frame(payload: dict, numeric: list[str], categorical: list[str]) -> pd.DataFrame:
    """Convert a single prediction payload into a one-row feature dataframe.

    Only features the trained model actually uses are included, and missing
    optional values are left as ``NaN`` so the pipeline's imputers handle them
    exactly as they did during training.
    """
    row: dict[str, object] = {}
    for col in numeric + categorical:
        value = payload.get(col, None)
        row[col] = np.nan if value is None or value == "" else value
    return pd.DataFrame([row], columns=numeric + categorical)
