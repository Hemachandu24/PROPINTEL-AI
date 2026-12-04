"""Reproducible SYNTHETIC Indian residential property dataset generator.

=========================================================================
IMPORTANT - DATA PROVENANCE
=========================================================================
This module generates **SYNTHETIC** data. It does NOT describe real
property transactions in India and must never be presented as real
market data. Every artefact, UI label and document that consumes this
data is tagged ``SYNTHETIC``.

Why synthetic data is shipped:
    A legitimate, licence-clear Indian property transaction dataset could
    not be downloaded automatically in this environment (Kaggle datasets
    require an authenticated account). The application therefore ships a
    fully documented, reproducible generator so that the whole
    machine-learning pipeline is genuinely trainable and demonstrable.

How to use real data instead:
    Use the Dataset Explorer / ``POST /api/dataset/upload`` upload flow,
    provide the Kaggle CSV, map its columns, and retrain from the admin
    Machine-Learning Laboratory. The pipeline is dataset-agnostic.

-------------------------------------------------------------------------
Generation model (documented so results are reproducible and auditable)
-------------------------------------------------------------------------
    price_inr = area_sqft * base_ppsf(city) * locality_mult * type_mult
                        * furnish_mult * age_factor * (1 + 0.03 * parking)
              + 150000 * bedrooms
              + 120000 * bathrooms
              +  60000 * balconies
              + multiplicative_noise(10%)

The multiplicative structure deliberately introduces mild interaction
effects between ``area_sqft`` and the categorical features, so the
additive Multiple Linear Regression has to approximate them. This yields
a realistic, non-trivial R^2 instead of a trivially perfect fit.

The generator also injects a controlled amount of:
    * missing values (bedrooms, bathrooms, balconies, age_years, furnishing)
    * duplicate rows
    * outliers (unreasonable area / price values)

so that the preprocessing pipeline in :mod:`app.ml.preprocessing` has
real work to do and the cleaning summary is meaningful.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

#: Provenance tag stored with the dataset and displayed in the UI.
DATA_SOURCE_TAG = "SYNTHETIC"
DATA_SOURCE_LABEL = "SYNTHETIC (generated, not real market data)"

#: Base price per square foot by city, in INR. Order of magnitude only -
#: these are NOT quoted market rates.
CITY_BASE_PPSF: dict[str, int] = {
    "Mumbai": 22000,
    "Delhi NCR": 11500,
    "Bengaluru": 9500,
    "Pune": 8200,
    "Hyderabad": 7800,
    "Chennai": 7600,
    "Kolkata": 6200,
    "Ahmedabad": 5600,
    "Coimbatore": 5200,
    "Jaipur": 4800,
}

#: Localities per city with a deterministic price multiplier.
CITY_LOCALITIES: dict[str, dict[str, float]] = {
    "Mumbai": {"Andheri West": 1.20, "Powai": 1.28, "Thane": 0.92,
               "Bandra": 1.40, "Chembur": 1.05},
    "Delhi NCR": {"Dwarka": 0.98, "Gurugram Sector 54": 1.30, "Noida Sector 62": 0.90,
                  "Rohini": 0.85, "Saket": 1.18},
    "Bengaluru": {"Whitefield": 1.05, "Koramangala": 1.35, "Indiranagar": 1.30,
                  "Electronic City": 0.88, "Hebbal": 1.02, "Yelahanka": 0.82},
    "Pune": {"Hinjewadi": 1.02, "Kharadi": 1.10, "Baner": 1.12, "Wakad": 0.98,
             "Kothrud": 1.05},
    "Hyderabad": {"Gachibowli": 1.25, "Kondapur": 1.15, "Miyapur": 0.92,
                  "Banjara Hills": 1.38, "Kukatpally": 0.95},
    "Chennai": {"Velachery": 1.10, "OMR": 1.02, "Anna Nagar": 1.22,
                "Adyar": 1.28, "Tambaram": 0.85},
    "Kolkata": {"Salt Lake": 1.15, "New Town": 1.08, "Ballygunge": 1.30,
                "Behala": 0.88},
    "Ahmedabad": {"Satellite": 1.20, "Bopal": 1.05, "Maninagar": 0.92,
                  "SG Highway": 1.12},
    "Coimbatore": {"Peelamedu": 1.05, "Saibaba Colony": 1.18, "Gandhipuram": 0.95,
                   "Saravanampatti": 1.02},
    "Jaipur": {"Vaishali Nagar": 1.10, "Mansarovar": 1.02, "Malviya Nagar": 1.15,
               "Jagatpura": 0.95},
}

#: Property type multiplier and its typical area range in square feet.
PROPERTY_TYPES: dict[str, tuple[float, tuple[int, int]]] = {
    "Apartment": (1.00, (450, 2200)),
    "Builder Floor": (0.97, (600, 2000)),
    "Independent House": (1.08, (800, 3200)),
    "Villa": (1.25, (1500, 5000)),
    "Studio": (1.05, (300, 700)),
}

FURNISHING: dict[str, float] = {
    "Unfurnished": 1.000,
    "Semi-Furnished": 1.045,
    "Furnished": 1.090,
}

#: Annual depreciation applied to the built-up value.
ANNUAL_DEPRECIATION = 0.006
#: Parking premium.
PARKING_PREMIUM = 0.03
#: Standard deviation of the multiplicative noise term.
NOISE_SIGMA = 0.10


@dataclass(frozen=True)
class SyntheticDatasetInfo:
    """Metadata describing a generated synthetic dataset."""

    n_rows: int
    n_rows_before_cleaning: int
    seed: int
    source_tag: str
    source_label: str
    cities: list[str]
    generated_at: str


def generate_synthetic_dataset(
    n_rows: int = 6000,
    seed: int = 42,
    inject_missing: bool = True,
    inject_duplicates: bool = True,
    inject_outliers: bool = True,
) -> pd.DataFrame:
    """Generate a reproducible synthetic Indian property dataset.

    Parameters
    ----------
    n_rows:
        Number of *clean* records to generate before deliberate corruption.
    seed:
        Random seed - identical seeds produce identical datasets.
    inject_missing, inject_duplicates, inject_outliers:
        Toggle the deliberate data-quality defects used to demonstrate the
        preprocessing pipeline.

    Returns
    -------
    pandas.DataFrame with the canonical schema (plus ``data_source``).
    """
    rng = np.random.default_rng(seed)

    cities = list(CITY_BASE_PPSF.keys())
    # Slight non-uniform distribution: metros dominate, like real listings.
    city_weights = np.array([0.16, 0.15, 0.16, 0.10, 0.10, 0.09, 0.07, 0.06, 0.06, 0.05])
    city_weights = city_weights / city_weights.sum()

    chosen_cities = rng.choice(cities, size=n_rows, p=city_weights)
    property_type_names = list(PROPERTY_TYPES.keys())

    localities, type_names, areas = [], [], []
    for city in chosen_cities:
        locs = list(CITY_LOCALITIES[city].keys())
        localities.append(rng.choice(locs))
        ptype = rng.choice(property_type_names)
        type_names.append(ptype)

    for ptype in type_names:
        lo, hi = PROPERTY_TYPES[ptype][1]
        areas.append(int(rng.integers(lo, hi + 1)))

    area_sqft = np.array(areas, dtype=float)

    # --- Numerical property features -------------------------------------
    bedrooms = np.clip(np.round(area_sqft / 550 + rng.normal(0, 0.6, n_rows)), 1, 7).astype(int)
    bathrooms = np.clip(np.round(bedrooms - 1 + rng.normal(0.2, 0.5, n_rows)), 1, 6).astype(int)
    balconies = np.clip(np.round(rng.normal(1.2, 0.8, n_rows)), 0, 4).astype(int)
    age_years = np.clip(np.round(rng.gamma(2.0, 3.0, n_rows)), 0, 45).astype(int)
    parking = (rng.random(n_rows) < 0.72).astype(int)

    furnishing_names = list(FURNISHING.keys())
    furnishing_weights = np.array([0.42, 0.38, 0.20])
    furnishing = rng.choice(furnishing_names, size=n_rows, p=furnishing_weights)

    # --- Deterministic price construction --------------------------------
    base_ppsf = np.array([CITY_BASE_PPSF[c] for c in chosen_cities], dtype=float)
    locality_mult = np.array(
        [CITY_LOCALITIES[c][l] for c, l in zip(chosen_cities, localities)], dtype=float
    )
    type_mult = np.array([PROPERTY_TYPES[t][0] for t in type_names], dtype=float)
    furnish_mult = np.array([FURNISHING[f] for f in furnishing], dtype=float)
    age_factor = 1.0 - ANNUAL_DEPRECIATION * age_years

    built_up_value = (
        area_sqft * base_ppsf * locality_mult * type_mult * furnish_mult * age_factor
        * (1.0 + PARKING_PREMIUM * parking)
    )
    price = (
        built_up_value
        + 150_000 * bedrooms
        + 120_000 * bathrooms
        + 60_000 * balconies
    )
    # Realistic heteroscedastic noise -> an honest, non-perfect R^2.
    price = price * (1.0 + rng.normal(0.0, NOISE_SIGMA, n_rows))

    df = pd.DataFrame(
        {
            "city": chosen_cities,
            "locality": localities,
            "property_type": type_names,
            "area_sqft": np.round(area_sqft).astype(int),
            "bedrooms": bedrooms,
            "bathrooms": bathrooms,
            "balconies": balconies,
            "age_years": age_years,
            "furnishing_status": furnishing,
            "parking": parking,
            "price_inr": np.round(price).astype(np.int64),
        }
    )

    n_clean = len(df)

    # --- Deliberate data-quality defects ---------------------------------
    if inject_missing:
        df = _inject_missing(df, rng)
    if inject_outliers:
        df = _inject_outliers(df, rng)
    if inject_duplicates:
        df = _inject_duplicates(df, rng)

    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    df["data_source"] = DATA_SOURCE_TAG
    df.attrs["n_rows_before_cleaning"] = n_clean
    df.attrs["seed"] = seed
    return df


def _inject_missing(df: pd.DataFrame, rng) -> pd.DataFrame:
    """Blank out a realistic fraction of optional columns."""
    df = df.copy()
    specs = {
        "bedrooms": 0.010,
        "bathrooms": 0.025,
        "balconies": 0.120,
        "age_years": 0.070,
        "furnishing_status": 0.035,
    }
    n = len(df)
    for col, frac in specs.items():
        idx = rng.choice(n, size=int(n * frac), replace=False)
        df.loc[idx, col] = np.nan
    # Force the correct nullable dtypes so pandas keeps the NaNs.
    for col in ("bedrooms", "bathrooms", "balconies", "age_years"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _inject_outliers(df: pd.DataFrame, rng) -> pd.DataFrame:
    """Insert a handful of unreasonable area/price values."""
    df = df.copy()
    n = len(df)
    idx = rng.choice(n, size=max(3, n // 500), replace=False)
    for i in idx:
        if rng.random() < 0.5:
            df.loc[i, "area_sqft"] = int(rng.integers(25_000, 90_000))   # absurd area
        else:
            df.loc[i, "price_inr"] = int(df.loc[i, "price_inr"] * rng.uniform(8, 25))
    return df


def _inject_duplicates(df: pd.DataFrame, rng) -> pd.DataFrame:
    """Duplicate ~3% of records (exact duplicates)."""
    n_dup = max(3, int(len(df) * 0.03))
    dup_rows = df.sample(n=n_dup, random_state=int(rng.integers(0, 10_000)))
    return pd.concat([df, dup_rows], ignore_index=True)
