"""PROPINTEL AI - offline model training CLI.

Usage
-----
    python ml/train.py                 # bootstrap dataset + train + promote
    python ml/train.py --no-promote    # train and register without promoting
    python ml/train.py --rows 12000    # regenerate a larger synthetic dataset

This is the same code path the admin "Retrain model" API endpoint uses
(``app.services.model_service.run_training``); it is wrapped in a CLI so the
pipeline can be run and reproduced without the web application.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.services import dataset_service, model_service  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Train the PROPINTEL AI Linear Regression model.")
    parser.add_argument("--rows", type=int, default=None,
                        help="Regenerate the synthetic dataset with N rows before training.")
    parser.add_argument("--no-promote", action="store_true",
                        help="Register the model without making it the production model.")
    parser.add_argument("--skip-comparison", action="store_true",
                        help="Skip the academic comparison algorithms.")
    args = parser.parse_args()

    if args.rows:
        print(f"[1/3] Regenerating synthetic dataset with {args.rows} rows ...")
        bundle = dataset_service.build_synthetic_dataset(n_rows=args.rows)
    else:
        print("[1/3] Loading dataset (generating SYNTHETIC data on first run) ...")
        bundle = dataset_service.ensure_dataset()

    info = bundle.info
    print(f"      source      : {info.get('source_label')}")
    print(f"      file        : {info.get('filename')}")
    print(f"      rows        : {len(bundle.df):,}")
    print(f"      columns     : {', '.join(bundle.df.columns)}")

    print("[2/3] Training Multiple Linear Regression (80/20 split, random_state=42) ...")
    result = model_service.run_training(
        triggered_by="cli",
        promote=not args.no_promote,
        run_comparison=not args.skip_comparison,
    )

    metrics = result["metrics"]
    print("[3/3] Results (computed on the held-out test split, not hard-coded)")
    print(f"      model version : v{result['version']}  ({result['algorithm']})")
    print(f"      train / test  : {result['n_train']:,} / {result['n_test']:,}")
    print(f"      MAE           : {model_service.format_inr(metrics['mae'])}")
    print(f"      MSE           : {metrics['mse']:.4e}")
    print(f"      RMSE          : {model_service.format_inr(metrics['rmse'])}")
    print(f"      R^2           : {metrics['r2']:.4f}")
    cv = result.get("cross_validation") or {}
    if cv:
        print(f"      5-fold CV R^2 : {cv['r2_mean']:.4f} +/- {cv['r2_std']:.4f}")
    print(f"      promoted      : {result.get('promoted')}")
    if not result.get("promoted"):
        print(f"      blocked       : {result.get('promotion_blocked_reason')}")

    if result.get("comparison"):
        print("      comparison (same test split):")
        for row in result["comparison"]:
            marker = " <- primary" if row.get("is_primary") else ""
            print(f"        - {row['model']:<26} R2={row['r2']:.4f}  RMSE={row['rmse']:,.0f}{marker}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
