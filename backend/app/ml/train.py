"""Model training and evaluation.

Primary algorithm: **Multiple Linear Regression** (``LinearRegression``).
Comparison algorithms (Decision Tree, Random Forest, Ridge) are trained for
academic evaluation only and never replace the primary model automatically.

All reported metrics are computed on the held-out test split, which is never
touched during fitting or model selection.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor

from app.ml.preprocessing import available_features, build_preprocessor
from app.ml.schema import TARGET_COLUMN

#: Primary, default, deployed algorithm.
PRIMARY_ALGORITHM = "Multiple Linear Regression"
PRIMARY_ESTIMATOR_NAME = "LinearRegression"

#: Academic comparison algorithms (never auto-deployed).
COMPARISON_ALGORITHMS: dict[str, object] = {
    "Ridge Regression": Ridge(alpha=1.0, random_state=42),
    "Decision Tree Regressor": DecisionTreeRegressor(max_depth=12, random_state=42),
    "Random Forest Regressor": RandomForestRegressor(
        n_estimators=200, max_depth=16, random_state=42, n_jobs=-1
    ),
}

#: Maximum number of residual points returned to the frontend for plotting.
MAX_PLOT_POINTS = 400


@dataclass
class TrainingResult:
    """Everything produced by one training run (fully serialisable)."""

    algorithm: str
    estimator: str
    feature_names: list[str] = field(default_factory=list)
    numeric_features: list[str] = field(default_factory=list)
    categorical_features: list[str] = field(default_factory=list)
    n_samples: int = 0
    n_train: int = 0
    n_test: int = 0
    intercept: float = 0.0
    coefficients: list[dict] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    cross_validation: dict = field(default_factory=dict)
    comparison: list[dict] = field(default_factory=list)
    residuals: list[dict] = field(default_factory=list)
    predictions_sample: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def train_linear_regression(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
    run_comparison: bool = True,
    run_cross_validation: bool = True,
) -> tuple[Pipeline, TrainingResult]:
    """Train the primary Multiple Linear Regression pipeline.

    Returns
    -------
    (pipeline, result)
        The fitted scikit-learn ``Pipeline`` (imputer + one-hot + OLS) and a
        fully populated :class:`TrainingResult`.
    """
    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Target column '{TARGET_COLUMN}' is missing from the dataset.")

    numeric, categorical = available_features(df)
    if not numeric and not categorical:
        raise ValueError("No usable feature columns were found in the dataset.")

    features = numeric + categorical
    X = df[features]
    y = pd.to_numeric(df[TARGET_COLUMN], errors="coerce")

    mask = y.notna()
    X, y = X[mask], y[mask]

    # --- 80 / 20 split, test data kept completely separate --------------------
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor(numeric, categorical)),
            ("regressor", LinearRegression()),
        ]
    )
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    metrics = _regression_metrics(y_test, y_pred)
    metrics.update(
        {
            "n_train": int(len(X_train)),
            "n_test": int(len(X_test)),
            "train_ratio": round(len(X_train) / (len(X_train) + len(X_test)), 4),
            "test_ratio": round(len(X_test) / (len(X_train) + len(X_test)), 4),
        }
    )

    result = TrainingResult(
        algorithm=PRIMARY_ALGORITHM,
        estimator=PRIMARY_ESTIMATOR_NAME,
        numeric_features=numeric,
        categorical_features=categorical,
        n_samples=int(len(X)),
        n_train=int(len(X_train)),
        n_test=int(len(X_test)),
        metrics=metrics,
    )
    result.feature_names, result.intercept, result.coefficients = _extract_coefficients(pipeline)
    result.residuals, result.predictions_sample = _residual_payload(y_test, y_pred)

    if run_cross_validation:
        result.cross_validation = _cross_validate(pipeline, X_train, y_train, random_state)

    if run_comparison:
        result.comparison = _compare_models(
            X_train, X_test, y_train, y_test, numeric, categorical, random_state
        )

    result.notes.append(
        "Metrics are computed on a held-out 20% test split (random_state=42) that "
        "is never used for fitting or model selection."
    )
    result.notes.append(
        "Regression coefficients describe the model's learned associations and do "
        "not establish causal relationships between features and price."
    )
    return pipeline, result


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _regression_metrics(y_true, y_pred) -> dict:
    mse = float(mean_squared_error(y_true, y_pred))
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mse": mse,
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_true, y_pred)),
    }


def _extract_coefficients(pipeline: Pipeline) -> tuple[list[str], float, list[dict]]:
    """Expand the fitted coefficient vector back to human-readable feature names."""
    preprocessor = pipeline.named_steps["preprocessor"]
    regressor: LinearRegression = pipeline.named_steps["regressor"]

    try:
        names = list(preprocessor.get_feature_names_out())
    except Exception:  # pragma: no cover - defensive
        names = [f"feature_{i}" for i in range(len(regressor.coef_))]

    coefficients = [
        {
            "feature": _pretty_feature_name(name),
            "raw_feature": name,
            "coefficient": float(coef),
            "direction": "positive" if coef >= 0 else "negative",
        }
        for name, coef in zip(names, regressor.coef_)
    ]
    coefficients.sort(key=lambda c: abs(c["coefficient"]), reverse=True)
    return names, float(regressor.intercept_), coefficients


def _pretty_feature_name(name: str) -> str:
    """``cat__city_Mumbai`` -> ``city = Mumbai`` for display purposes."""
    if name.startswith("num__"):
        return name[len("num__"):]
    if name.startswith("cat__"):
        body = name[len("cat__"):]
        return body.replace("_", " = ", 1)
    return name


def _residual_payload(y_test: pd.Series, y_pred: np.ndarray) -> tuple[list[dict], list[dict]]:
    residual_df = pd.DataFrame(
        {"actual": np.asarray(y_test, dtype=float), "predicted": np.asarray(y_pred, dtype=float)}
    )
    residual_df["residual"] = residual_df["actual"] - residual_df["predicted"]

    if len(residual_df) > MAX_PLOT_POINTS:
        sample = residual_df.sample(MAX_PLOT_POINTS, random_state=42)
    else:
        sample = residual_df

    points = [
        {
            "actual": float(r.actual),
            "predicted": float(r.predicted),
            "residual": float(r.residual),
        }
        for r in sample.itertuples(index=False)
    ]
    return points, points


def _cross_validate(
    pipeline: Pipeline, X_train, y_train, random_state: int, folds: int = 5
) -> dict:
    cv = KFold(n_splits=folds, shuffle=True, random_state=random_state)
    r2_scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="r2", n_jobs=-1)
    rmse_scores = -cross_val_score(
        pipeline, X_train, y_train, cv=cv, scoring="neg_root_mean_squared_error", n_jobs=-1
    )
    return {
        "folds": folds,
        "scoring_note": "5-fold KFold cross-validation performed on the training split only.",
        "r2_scores": [float(s) for s in r2_scores],
        "r2_mean": float(np.mean(r2_scores)),
        "r2_std": float(np.std(r2_scores)),
        "rmse_scores": [float(s) for s in rmse_scores],
        "rmse_mean": float(np.mean(rmse_scores)),
        "rmse_std": float(np.std(rmse_scores)),
    }


def _compare_models(
    X_train, X_test, y_train, y_test, numeric, categorical, random_state
) -> list[dict]:
    """Fit the comparison algorithms on the SAME split for a fair comparison."""
    rows: list[dict] = []

    primary = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor(numeric, categorical)),
            ("regressor", LinearRegression()),
        ]
    )
    primary.fit(X_train, y_train)
    row = {"model": PRIMARY_ALGORITHM, "is_primary": True}
    row.update(_regression_metrics(y_test, primary.predict(X_test)))
    rows.append(row)

    for name, estimator in COMPARISON_ALGORITHMS.items():
        pipe = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor(numeric, categorical)),
                ("regressor", estimator),
            ]
        )
        pipe.fit(X_train, y_train)
        row = {"model": name, "is_primary": False}
        row.update(_regression_metrics(y_test, pipe.predict(X_test)))
        rows.append(row)

    return rows
