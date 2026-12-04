"""Canonical dataset schema and flexible column mapping.

Real-world Indian property datasets use many different column names. This
module defines:

* ``CANONICAL_COLUMNS`` - the internal schema the whole application speaks.
* ``COLUMN_ALIASES`` - known alternative names found in public datasets.
* :func:`resolve_column_mapping` - automatic detection, with manual override.
* :func:`apply_column_mapping` - rename + keep only the canonical columns.

Nothing here assumes that *all* optional features exist. ``area_sqft``,
``city`` and ``price_inr`` are the only mandatory columns.
"""

from __future__ import annotations

import re
from typing import Iterable

# --------------------------------------------------------------------------
# Canonical schema
# --------------------------------------------------------------------------

#: Every column the ML pipeline understands, in display order.
CANONICAL_COLUMNS: list[str] = [
    "city",
    "locality",
    "property_type",
    "area_sqft",
    "bedrooms",
    "bathrooms",
    "balconies",
    "age_years",
    "furnishing_status",
    "parking",
    "price_inr",
]

#: Columns without which a dataset cannot be trained on.
REQUIRED_COLUMNS: list[str] = ["city", "area_sqft", "price_inr"]

#: Low-cardinality categorical features one-hot encoded by the model.
CATEGORICAL_FEATURES: list[str] = [
    "city",
    "locality",
    "property_type",
    "furnishing_status",
]

#: Numerical features used when present.
NUMERIC_FEATURES: list[str] = [
    "area_sqft",
    "bedrooms",
    "bathrooms",
    "balconies",
    "age_years",
    "parking",
]

#: The regression target.
TARGET_COLUMN = "price_inr"

#: Feature columns that may legitimately be absent from a dataset.
OPTIONAL_COLUMNS: list[str] = [
    c for c in CANONICAL_COLUMNS if c not in REQUIRED_COLUMNS and c != TARGET_COLUMN
]


# --------------------------------------------------------------------------
# Alias dictionary for automatic column detection
# --------------------------------------------------------------------------

def _norm(name: str) -> str:
    """Normalise a column header for fuzzy alias comparison."""
    return re.sub(r"[^a-z0-9]", "", str(name).strip().lower())


COLUMN_ALIASES: dict[str, set[str]] = {
    "city": {"city", "cityname", "locationcity", "metro", "region", "location"},
    "locality": {
        "locality", "localityname", "neighbourhood",
        "neighborhood", "suburb", "society", "project", "address",
    },
    "property_type": {
        "propertytype", "type", "propertystyle", "hometype", "category",
        "apartmenttype", "buildingtype",
    },
    "area_sqft": {
        "areasqft", "area", "sqft", "squarefeet", "builtuparea", "carpetarea",
        "superbuiltuparea", "totalarea", "sizeinsqft", "areainsqft", "bhkarea",
    },
    "bedrooms": {"bedrooms", "bedroom", "bhk", "bhkcount", "noofbedrooms", "rooms"},
    "bathrooms": {"bathrooms", "bathroom", "bath", "baths", "noofbathrooms", "toilets"},
    "balconies": {"balconies", "balcony", "balconycount", "noofbalconies"},
    "age_years": {
        "ageyears", "age", "propertyage", "ageofproperty", "yearsold",
        "buildingage", "ageinyears",
    },
    "furnishing_status": {
        "furnishingstatus", "furnishing", "furnished", "furnish", "furnishstatus",
    },
    "parking": {
        "parking", "parkingspace", "carparking", "parkings", "parkingavailable",
        "noofparking", "parkingcount",
    },
    "price_inr": {
        "priceinr", "price", "cost", "saleprice", "amount", "priceinrs",
        "priceinrupees", "totalprice", "value", "target",
    },
}


def resolve_column_mapping(
    columns: Iterable[str],
    manual: dict[str, str] | None = None,
) -> dict[str, str]:
    """Map canonical field -> actual column name present in the dataframe.

    ``manual`` (canonical -> source) takes precedence, enabling the UI column
    mapping step. Detection is case/punctuation insensitive and falls back to
    substring matching for aliases such as ``Super Built up area``.
    """
    manual = {k: v for k, v in (manual or {}).items() if v}
    available = {_norm(c): c for c in columns}
    mapping: dict[str, str] = {}

    for canonical in CANONICAL_COLUMNS:
        if canonical in manual and manual[canonical] in list(columns):
            mapping[canonical] = manual[canonical]
            continue

        # exact normalised match against canonical name + aliases
        candidates = {_norm(canonical)} | COLUMN_ALIASES.get(canonical, set())
        for cand in sorted(candidates, key=len, reverse=True):
            if cand in available:
                mapping[canonical] = available[cand]
                break
        else:
            # substring fallback (guarded by a minimum length to avoid noise)
            for cand in sorted(candidates, key=len, reverse=True):
                if len(cand) < 4:
                    continue
                hit = next((orig for n, orig in available.items() if cand in n), None)
                if hit:
                    mapping[canonical] = hit
                    break

    return mapping


def apply_column_mapping(df, mapping: dict[str, str]):
    """Return a dataframe renamed to canonical columns (only mapped columns)."""
    import pandas as pd

    keep = {src: canon for canon, src in mapping.items() if src in df.columns}
    out = df[list(keep.keys())].rename(columns=keep)
    # Guarantee every canonical column exists (missing ones become NaN) so the
    # downstream pipeline does not need conditional logic.
    for col in CANONICAL_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    return out[CANONICAL_COLUMNS]
