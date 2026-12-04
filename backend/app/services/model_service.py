"""Model inference, registry inspection, training orchestration and analytics."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache

import numpy as np
import pandas as pd

from app.core.config import settings
from app.ml.preprocessing import available_features, build_feature_frame
from app.ml import registry
from app.ml.schema import TARGET_COLUMN
from app.services import dataset_service

# Minimum quality bar a newly trained model must clear before it may replace
# the production model.
MIN_ACCEPTABLE_R2 = 0.50
MAX_RELATIVE_DEGRADATION = 0.10  # 10% worse R^2 than the incumbent is rejected

DISCLAIMER = (
    "This valuation is a statistical estimate produced by a multiple linear "
    "regression model trained on the loaded dataset. It is an academic "
    "demonstration and must not be used as a substitute for a professional "
    "property appraisal, legal advice or a bank valuation."
)


# --------------------------------------------------------------------------
# Indian currency formatting
# --------------------------------------------------------------------------

def format_inr(amount: float) -> str:
    """Format a number using the Indian grouping convention (e.g. ₹85,00,000)."""
    try:
        value = int(round(float(amount)))
    except (TypeError, ValueError):
        return "₹0"
    negative = value < 0
    digits = str(abs(value))
    if len(digits) <= 3:
        grouped = digits
    else:
        head, tail = digits[:-3], digits[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        grouped = ",".join(parts + [tail])
    return f"{'-' if negative else ''}₹{grouped}"


# --------------------------------------------------------------------------
# Pipeline loading (cached per version)
# --------------------------------------------------------------------------

@lru_cache(maxsize=4)
def _load_pipeline_cached(version: int):
    return registry.load_pipeline(version)


def get_production_pipeline():
    meta = registry.current_metadata()
    if meta is None:
        raise registry.ModelNotFoundError(
            "No production model is available. Train one with `python ml/train.py`."
        )
    return _load_pipeline_cached(int(meta["version"])), meta


# --------------------------------------------------------------------------
# Prediction
# --------------------------------------------------------------------------

def predict_property(payload: dict) -> dict:
    """Run the real trained pipeline for a single property payload."""
    pipeline, meta = get_production_pipeline()
    numeric = meta.get("numeric_features", [])
    categorical = meta.get("categorical_features", [])

    frame = build_feature_frame(payload, numeric, categorical)
    predicted = float(pipeline.predict(frame)[0])
    predicted = max(predicted, 0.0)

    area = payload.get("area_sqft")
    try:
        area_val = float(area) if area not in (None, "") else None
    except (TypeError, ValueError):
        area_val = None
    price_per_sqft = (predicted / area_val) if area_val and area_val > 0 else None

    return {
        "predicted_price_inr": round(predicted, 2),
        "predicted_price_formatted": format_inr(predicted),
        "price_per_sqft_inr": round(price_per_sqft, 2) if price_per_sqft else None,
        "price_per_sqft_formatted": format_inr(price_per_sqft) if price_per_sqft else None,
        "input_features": {k: v for k, v in payload.items() if v not in (None, "")},
        "model": {
            "name": meta.get("algorithm", "Multiple Linear Regression"),
            "estimator": meta.get("estimator", "LinearRegression"),
            "version": meta.get("version"),
            "trained_at": meta.get("trained_at") or meta.get("created_at"),
            "r2": (meta.get("metrics") or {}).get("r2"),
            "rmse": (meta.get("metrics") or {}).get("rmse"),
            "mae": (meta.get("metrics") or {}).get("mae"),
        },
        "metrics": meta.get("metrics", {}),
        "data_source": meta.get("dataset_source_label", "UNKNOWN"),
        "predicted_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": DISCLAIMER,
    }


def compare_properties(payloads: list[dict]) -> dict:
    """Predict each candidate property and produce comparison-ready rows."""
    results = []
    for i, payload in enumerate(payloads, start=1):
        prediction = predict_property(payload)
        results.append(
            {
                "label": payload.get("label") or f"Property {i}",
                "input_features": prediction["input_features"],
                "predicted_price_inr": prediction["predicted_price_inr"],
                "predicted_price_formatted": prediction["predicted_price_formatted"],
                "price_per_sqft_inr": prediction["price_per_sqft_inr"],
                "price_per_sqft_formatted": prediction["price_per_sqft_formatted"],
            }
        )

    prices = [r["predicted_price_inr"] for r in results]
    cheapest = min(results, key=lambda r: r["predicted_price_inr"]) if results else None
    return {
        "results": results,
        "cheapest": cheapest["label"] if cheapest else None,
        "most_expensive": max(results, key=lambda r: r["predicted_price_inr"])["label"] if results else None,
        "average_price_inr": float(np.mean(prices)) if prices else None,
        "spread_inr": float(max(prices) - min(prices)) if prices else None,
        "model": results and {"name": "Multiple Linear Regression"},
        "disclaimer": DISCLAIMER,
    }


# --------------------------------------------------------------------------
# Registry info
# --------------------------------------------------------------------------

def model_info() -> dict:
    registry_data = registry.read_registry()
    meta = registry.current_metadata()
    if meta is None:
        return {
            "model_available": False,
            "message": (
                "No trained model is registered. Run `python ml/train.py` to train the "
                "Multiple Linear Regression model."
            ),
            "algorithm": "Multiple Linear Regression",
            "versions": registry_data.get("versions", []),
        }
    return {
        "model_available": True,
        "algorithm": meta.get("algorithm"),
        "estimator": meta.get("estimator"),
        "version": meta.get("version"),
        "trained_at": meta.get("trained_at"),
        "training_duration_seconds": meta.get("training_duration_seconds"),
        "n_samples": meta.get("n_samples"),
        "n_train": meta.get("n_train"),
        "n_test": meta.get("n_test"),
        "numeric_features": meta.get("numeric_features", []),
        "categorical_features": meta.get("categorical_features", []),
        "target": TARGET_COLUMN,
        "metrics": meta.get("metrics", {}),
        "dataset_version": meta.get("dataset_version"),
        "dataset_source_label": meta.get("dataset_source_label"),
        "dataset_filename": meta.get("dataset_filename"),
        "triggered_by": meta.get("triggered_by"),
        "versions": registry_data.get("versions", []),
        "current_version": registry_data.get("current_version"),
    }


def model_metrics() -> dict:
    """Full metric detail for the current model, including the ML-Lab payload."""
    meta = registry.current_metadata()
    if meta is None:
        raise registry.ModelNotFoundError("No production model is registered.")
    result = _load_training_result(int(meta["version"]))
    return {
        "version": meta["version"],
        "algorithm": meta.get("algorithm"),
        "metrics": meta.get("metrics", {}),
        "cross_validation": (result or {}).get("cross_validation", {}),
        "comparison": (result or {}).get("comparison", []),
        "intercept": (result or {}).get("intercept"),
        "coefficients": (result or {}).get("coefficients", []),
        "residuals": (result or {}).get("residuals", []),
        "numeric_features": meta.get("numeric_features", []),
        "categorical_features": meta.get("categorical_features", []),
        "notes": (result or {}).get("notes", []),
    }


def model_history() -> list[dict]:
    versions = registry.list_versions()
    return sorted(versions, key=lambda v: int(v.get("version", 0)), reverse=True)


def _load_training_result(version: int) -> dict | None:
    path = settings.models_path / f"training_result_v{version}.json"
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


# --------------------------------------------------------------------------
# Training orchestration
# --------------------------------------------------------------------------

def run_training(
    *,
    triggered_by: str = "cli",
    promote: bool = True,
    run_comparison: bool = True,
) -> dict:
    """Train, evaluate, persist and (optionally) promote a new model version.

    The trained pipeline is validated before promotion; a model that fails
    validation is still stored (for audit) but never becomes the production
    model.
    """
    from app.ml.train import train_linear_regression  # local import avoids cycle

    started = datetime.now(timezone.utc)
    bundle = dataset_service.ensure_dataset()
    df = bundle.df
    version = registry.next_version()

    pipeline, result = train_linear_regression(
        df, test_size=0.2, random_state=42, run_comparison=run_comparison
    )
    duration = (datetime.now(timezone.utc) - started).total_seconds()

    metrics = result.metrics
    validation = validate_candidate(metrics)

    payload = result.to_dict()
    payload["version"] = version
    payload["trained_at"] = datetime.now(timezone.utc).isoformat()
    payload["training_duration_seconds"] = round(duration, 2)
    payload["triggered_by"] = triggered_by
    payload["validation"] = validation
    payload["dataset_filename"] = bundle.info.get("filename")
    payload["dataset_version"] = bundle.info.get("version", 1)
    payload["dataset_source_tag"] = bundle.info.get("source_tag")
    payload["dataset_source_label"] = bundle.info.get("source_label")

    registry.save_artifact(
        pipeline,
        version=version,
        metadata={
            "algorithm": result.algorithm,
            "estimator": result.estimator,
            "metrics": metrics,
            "cross_validation_summary": {
                "r2_mean": result.cross_validation.get("r2_mean"),
                "r2_std": result.cross_validation.get("r2_std"),
                "rmse_mean": result.cross_validation.get("rmse_mean"),
            },
            "numeric_features": result.numeric_features,
            "categorical_features": result.categorical_features,
            "n_samples": result.n_samples,
            "n_train": result.n_train,
            "n_test": result.n_test,
            "trained_at": payload["trained_at"],
            "training_duration_seconds": payload["training_duration_seconds"],
            "triggered_by": triggered_by,
            "dataset_filename": payload["dataset_filename"],
            "dataset_version": payload["dataset_version"],
            "dataset_source_tag": payload["dataset_source_tag"],
            "dataset_source_label": payload["dataset_source_label"],
            "validation": validation,
        },
    )

    result_file = settings.models_path / f"training_result_v{version}.json"
    with result_file.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str)

    if promote and validation["passed"]:
        registry.promote(version)
        payload["promoted"] = True
    else:
        payload["promoted"] = False
        payload["promotion_blocked_reason"] = validation.get("reasons", [])

    return payload


def validate_candidate(metrics: dict) -> dict:
    """Gate that decides whether a candidate may replace the production model."""
    reasons: list[str] = []
    r2 = metrics.get("r2", float("-inf"))

    if r2 < MIN_ACCEPTABLE_R2:
        reasons.append(
            f"Test R² of {r2:.3f} is below the minimum acceptable threshold of "
            f"{MIN_ACCEPTABLE_R2:.2f}."
        )

    current = registry.current_metadata()
    if current and current.get("metrics"):
        current_r2 = float(current["metrics"].get("r2", 0.0))
        floor = current_r2 * (1 - MAX_RELATIVE_DEGRADATION)
        if r2 < floor:
            reasons.append(
                f"Test R² of {r2:.3f} degrades more than "
                f"{int(MAX_RELATIVE_DEGRADATION * 100)}% versus the production model "
                f"({current_r2:.3f})."
            )

    return {
        "passed": not reasons,
        "reasons": reasons,
        "min_acceptable_r2": MIN_ACCEPTABLE_R2,
        "max_relative_degradation": MAX_RELATIVE_DEGRADATION,
    }


# --------------------------------------------------------------------------
# Analytics (dataset-derived, no synthetic/derived numbers invented)
# --------------------------------------------------------------------------

def analytics_overview() -> dict:
    bundle = dataset_service.ensure_dataset()
    df = bundle.df
    price = pd.to_numeric(df[TARGET_COLUMN], errors="coerce").dropna()
    area = pd.to_numeric(df["area_sqft"], errors="coerce")

    ppsf = (price / area.loc[price.index]).replace([np.inf, -np.inf], np.nan).dropna()

    meta = registry.current_metadata() or {}
    return {
        "dataset": {
            "total_records": int(len(df)),
            "source_label": bundle.info.get("source_label"),
            "source_tag": bundle.info.get("source_tag"),
            "filename": bundle.info.get("filename"),
        },
        "prices": {
            "average_price_inr": float(price.mean()) if len(price) else None,
            "average_price_formatted": format_inr(price.mean()) if len(price) else None,
            "median_price_inr": float(price.median()) if len(price) else None,
            "min_price_inr": float(price.min()) if len(price) else None,
            "max_price_inr": float(price.max()) if len(price) else None,
            "average_price_per_sqft_inr": float(ppsf.mean()) if len(ppsf) else None,
        },
        "model": {
            "algorithm": meta.get("algorithm", "Multiple Linear Regression"),
            "version": meta.get("version"),
            "trained_at": meta.get("trained_at"),
            "metrics": meta.get("metrics", {}),
            "available": meta is not None and bool(meta),
        },
        "cities_count": int(df["city"].nunique()) if "city" in df.columns else 0,
        "localities_count": int(df["locality"].nunique())
        if "locality" in df.columns else 0,
    }


def analytics_cities() -> dict:
    bundle = dataset_service.ensure_dataset()
    df = bundle.df.copy()
    df[TARGET_COLUMN] = pd.to_numeric(df[TARGET_COLUMN], errors="coerce")
    df["area_sqft"] = pd.to_numeric(df["area_sqft"], errors="coerce")
    df["price_per_sqft"] = df[TARGET_COLUMN] / df["area_sqft"]
    df = df[df[TARGET_COLUMN].notna() & df["area_sqft"].notna() & (df["area_sqft"] > 0)]

    grouped = df.groupby("city").agg(
        count=(TARGET_COLUMN, "size"),
        avg_price=(TARGET_COLUMN, "mean"),
        median_price=(TARGET_COLUMN, "median"),
        min_price=(TARGET_COLUMN, "min"),
        max_price=(TARGET_COLUMN, "max"),
        avg_price_per_sqft=("price_per_sqft", "mean"),
        avg_area=("area_sqft", "mean"),
    )
    grouped = grouped.sort_values("avg_price", ascending=False)

    cities = [
        {
            "city": city,
            "count": int(row["count"]),
            "avg_price_inr": float(row["avg_price"]),
            "avg_price_formatted": format_inr(row["avg_price"]),
            "median_price_inr": float(row["median_price"]),
            "min_price_inr": float(row["min_price"]),
            "max_price_inr": float(row["max_price"]),
            "avg_price_per_sqft_inr": float(row["avg_price_per_sqft"]),
            "avg_area_sqft": float(row["avg_area"]),
        }
        for city, row in grouped.iterrows()
    ]

    localities: list[dict] = []
    if "locality" in df.columns:
        loc_grouped = df.groupby(["city", "locality"]).agg(
            count=(TARGET_COLUMN, "size"),
            avg_price=(TARGET_COLUMN, "mean"),
            avg_price_per_sqft=("price_per_sqft", "mean"),
        ).reset_index()
        localities = [
            {
                "city": row["city"],
                "locality": row["locality"],
                "count": int(row["count"]),
                "avg_price_inr": float(row["avg_price"]),
                "avg_price_formatted": format_inr(row["avg_price"]),
                "avg_price_per_sqft_inr": float(row["avg_price_per_sqft"]),
            }
            for _, row in loc_grouped.sort_values("avg_price", ascending=False).iterrows()
        ]

    return {"cities": cities, "localities": localities, "source_label": bundle.info.get("source_label")}


def price_distribution(bins: int = 12) -> dict:
    bundle = dataset_service.ensure_dataset()
    price = pd.to_numeric(bundle.df[TARGET_COLUMN], errors="coerce").dropna()
    if price.empty:
        return {"bins": [], "source_label": bundle.info.get("source_label")}

    counts, edges = np.histogram(price.to_numpy(), bins=bins)
    histogram = [
        {
            "bin_start_inr": float(edges[i]),
            "bin_end_inr": float(edges[i + 1]),
            "label": f"{format_inr(edges[i])} – {format_inr(edges[i + 1])}",
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]

    property_types: list[dict] = []
    if "property_type" in bundle.df.columns:
        pt = bundle.df.groupby("property_type")[TARGET_COLUMN].agg(["count", "mean"])
        property_types = [
            {
                "property_type": name,
                "count": int(row["count"]),
                "avg_price_inr": float(row["mean"]),
                "avg_price_formatted": format_inr(row["mean"]),
            }
            for name, row in pt.iterrows()
        ]

    return {
        "bins": histogram,
        "property_types": property_types,
        "mean_inr": float(price.mean()),
        "median_inr": float(price.median()),
        "source_label": bundle.info.get("source_label"),
    }
