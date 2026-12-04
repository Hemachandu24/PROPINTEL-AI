"""PROPINTEL AI - offline model evaluation CLI.

Prints the *real* evaluation results of the currently registered production
model (read from ``models/registry.json`` + ``models/training_result_v{N}.json``)
and can render the academic figures (actual-vs-predicted, residuals,
coefficient chart, price distribution, city averages) into ``docs/figures``.

Usage
-----
    python ml/evaluate.py                 # print the report
    python ml/evaluate.py --plots         # also write PNG figures to docs/figures
    python ml/evaluate.py --version 2     # evaluate a specific model version

Nothing in this file is hard-coded: every number comes from the artefacts on
disk produced by ``ml/train.py`` / the admin retraining endpoint.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.core.config import settings  # noqa: E402
from app.ml.registry import ModelNotFoundError, current_metadata, get_version  # noqa: E402
from app.services import model_service  # noqa: E402

FIGURES_DIR = REPO_ROOT / "docs" / "figures"


def _load_result(version: int) -> dict | None:
    path = settings.models_path / f"training_result_v{version}.json"
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _fmt_inr(value: float | None) -> str:
    return model_service.format_inr(value) if value is not None else "n/a"


def print_report(version: int | None) -> dict:
    """Print a formatted evaluation report and return the underlying data."""
    meta = get_version(int(version)) if version else current_metadata()
    if meta is None:
        raise ModelNotFoundError(
            "No model is registered. Run `python ml/train.py` first."
        )

    result = _load_result(int(meta["version"])) or {}
    metrics = meta.get("metrics") or result.get("metrics") or {}
    cv = result.get("cross_validation") or {}
    comparison = result.get("comparison") or []
    coefficients = result.get("coefficients") or []

    line = "=" * 72
    print(line)
    print("PROPINTEL AI - MODEL EVALUATION REPORT")
    print(line)
    print(f"  Algorithm        : {meta.get('algorithm')}")
    print(f"  Estimator        : {meta.get('estimator')}")
    print(f"  Model version    : v{meta.get('version')}")
    print(f"  Trained at       : {meta.get('trained_at')}")
    print(f"  Dataset          : {meta.get('dataset_filename')} "
          f"({meta.get('dataset_source_tag')})")
    print(f"  Target           : price_inr")
    print(f"  Numeric features : {', '.join(meta.get('numeric_features') or [])}")
    print(f"  Categorical      : {', '.join(meta.get('categorical_features') or [])}")
    print(f"  Train / Test     : {metrics.get('n_train'):,} / {metrics.get('n_test'):,}")
    print("-" * 72)
    print("  Held-out test metrics (computed, never hard-coded)")
    print(f"    MAE            : {_fmt_inr(metrics.get('mae'))}")
    print(f"    MSE            : {metrics.get('mse'):,.2f}")
    print(f"    RMSE           : {_fmt_inr(metrics.get('rmse'))}")
    print(f"    R^2            : {metrics.get('r2'):.4f}")
    print(f"    Intercept      : {_fmt_inr(result.get('intercept'))}")

    if cv:
        print("-" * 72)
        print(f"  {cv.get('folds')}-fold cross-validation (training split only)")
        print(f"    R^2  mean +/- std : {cv['r2_mean']:.4f} +/- {cv['r2_std']:.4f}")
        print(f"    RMSE mean +/- std : {_fmt_inr(cv['rmse_mean'])} "
              f"+/- {_fmt_inr(cv['rmse_std'])}")

    if comparison:
        print("-" * 72)
        print("  Algorithm comparison (identical held-out test split)")
        for row in comparison:
            marker = "  <- PRIMARY (deployed)" if row.get("is_primary") else ""
            print(f"    {row['model']:<26} R2={row['r2']:.4f}  "
                  f"RMSE={row['rmse']:,.0f}{marker}")
        print("  Note: Linear Regression is the principal deployed model; the")
        print("  alternatives are reported for academic comparison only.")

    if coefficients:
        print("-" * 72)
        print("  Largest-magnitude coefficients (learned relationships, not causality)")
        ordered = sorted(coefficients, key=lambda c: abs(c.get("coefficient", 0)), reverse=True)
        for row in ordered[:12]:
            print(f"    {row['feature']:<34} {row['coefficient']:>16,.2f}  "
                  f"({row.get('direction')})")

    print(line)
    return {
        "meta": meta,
        "result": result,
        "metrics": metrics,
        "cross_validation": cv,
        "comparison": comparison,
        "coefficients": coefficients,
    }


def write_plots(data: dict) -> list[Path]:
    """Render the academic figures into ``docs/figures`` using matplotlib."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    import seaborn as sns

    sns.set_theme(style="whitegrid")
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    residuals = data["result"].get("residuals") or []
    coefficients = data["coefficients"] or []

    if residuals:
        frame = pd.DataFrame(residuals)
        actual = frame["actual"].to_numpy()
        predicted = frame["predicted"].to_numpy()
        resid = frame["residual"].to_numpy()

        # 1. Actual vs predicted with the y = x reference line.
        fig, ax = plt.subplots(figsize=(7, 6))
        ax.scatter(actual, predicted, s=8, alpha=0.35, color="#059669", edgecolor="none")
        lo, hi = float(min(actual.min(), predicted.min())), float(max(actual.max(), predicted.max()))
        ax.plot([lo, hi], [lo, hi], "--", color="#064E3B", linewidth=1.5, label="Perfect prediction")
        ax.set_xlabel("Actual price (INR)")
        ax.set_ylabel("Predicted price (INR)")
        ax.set_title(f"Actual vs Predicted - {data['meta'].get('algorithm')}")
        ax.legend(loc="upper left")
        fig.tight_layout()
        path = FIGURES_DIR / "actual_vs_predicted.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        written.append(path)

        # 2. Residual plot.
        fig, ax = plt.subplots(figsize=(7, 5))
        ax.scatter(predicted, resid, s=8, alpha=0.35, color="#0F172A", edgecolor="none")
        ax.axhline(0.0, color="#059669", linewidth=1.5)
        ax.set_xlabel("Predicted price (INR)")
        ax.set_ylabel("Residual (actual - predicted)")
        ax.set_title("Residual plot")
        fig.tight_layout()
        path = FIGURES_DIR / "residuals.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        written.append(path)

    if coefficients:
        top = sorted(coefficients, key=lambda c: abs(c.get("coefficient", 0)), reverse=True)[:15]
        names = [c["feature"].replace("num__", "").replace("cat__", "") for c in reversed(top)]
        values = [c["coefficient"] for c in reversed(top)]
        colors = ["#059669" if v >= 0 else "#B91C1C" for v in values]
        fig, ax = plt.subplots(figsize=(8, 7))
        ax.barh(names, values, color=colors)
        ax.set_xlabel("Coefficient value (INR)")
        ax.set_title("Top feature coefficients (Linear Regression)")
        fig.tight_layout()
        path = FIGURES_DIR / "coefficients.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        written.append(path)

    comparison = data["comparison"]
    if comparison:
        names = [row["model"].replace(" Regressor", "").replace(" Regression", "") for row in comparison]
        r2 = [row["r2"] for row in comparison]
        colors = ["#064E3B" if row.get("is_primary") else "#34D399" for row in comparison]
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.bar(names, r2, color=colors)
        ax.set_ylabel("R^2 (held-out test set)")
        ax.set_ylim(0, 1)
        ax.set_title("Algorithm comparison - Linear Regression is the primary model")
        fig.tight_layout()
        path = FIGURES_DIR / "algorithm_comparison.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        written.append(path)

    # Price distribution from the active dataset.
    try:
        from app.services import dataset_service

        bundle = dataset_service.ensure_dataset()
        price = pd.to_numeric(bundle.df["price_inr"], errors="coerce").dropna()
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.hist(price / 1e5, bins=40, color="#059669", alpha=0.85)
        ax.set_xlabel("Price (INR, lakh)")
        ax.set_ylabel("Number of properties")
        ax.set_title("Property price distribution (active dataset)")
        fig.tight_layout()
        path = FIGURES_DIR / "price_distribution.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        written.append(path)
    except Exception as exc:  # noqa: BLE001
        print(f"  (skipped price distribution figure: {exc})")

    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the PROPINTEL AI regression model.")
    parser.add_argument("--version", type=int, default=None,
                        help="Model version to evaluate (default: current production model).")
    parser.add_argument("--plots", action="store_true",
                        help="Render PNG figures into docs/figures.")
    args = parser.parse_args()

    try:
        data = print_report(args.version)
    except ModelNotFoundError as exc:
        print(f"ERROR: {exc}")
        return 1

    if args.plots:
        written = write_plots(data)
        print(f"\nFigures written to {FIGURES_DIR}:")
        for path in written:
            print(f"  - {path.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
