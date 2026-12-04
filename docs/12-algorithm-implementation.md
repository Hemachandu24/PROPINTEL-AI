# 12 — Algorithm Implementation

PROPINTEL AI's primary and deployed learning algorithm is **Multiple Linear
Regression (MLR)**, fitted by ordinary least squares (OLS). Ridge
Regression, a Decision Tree Regressor and a Random Forest Regressor are
trained **for academic comparison only** and are never deployed
automatically.

This chapter documents the algorithm choice, the mathematics, the exact
implementation, the model registry and the promotion gate. The measured
performance of each algorithm is reported in
[15-model-evaluation.md](15-model-evaluation.md).

## 12.1 Why Multiple Linear Regression

| Criterion | Justification |
| --- | --- |
| Interpretability | Each coefficient is a INR-per-unit effect, directly displayable in the Machine-Learning Laboratory. |
| Suitability of the target | Price is a continuous quantity; regression, not classification, is the correct task. |
| Statistical grounding | OLS has closed-form assumptions (linearity, independence, homoscedasticity) that can be stated and checked. |
| Baseline discipline | A linear baseline is the correct reference against which any more complex model must justify itself. |
| Dataset size | With 5,425 records and 71 encoded features, a linear model is well-conditioned and does not over-fit. |
| Reproducibility | OLS is deterministic; the same data always yields the same coefficients. |

The project brief mandates MLR as the primary algorithm; the comparison
models exist to answer the academic question *"does a non-linear model do
materially better on this data?"* — not to replace it.

## 12.2 The model equation

For a property *i*, the model estimates:

```
pricê_i = β0
        + β1 · area_sqft_i
        + β2 · bedrooms_i
        + β3 · bathrooms_i
        + β4 · balconies_i
        + β5 · age_years_i
        + β6 · parking_i
        + Σ_city    β · 1[city = c]
        + Σ_local   β · 1[locality = l]
        + Σ_type    β · 1[property_type = t]
        + Σ_furnish β · 1[furnishing = f]
```

Written compactly, with the one-hot encoded design matrix **X**:

```
y ≈ Xβ + ε
```

OLS chooses the coefficients that minimise the residual sum of squares:

```
β̂ = argmin_β  Σ_i (y_i − x_iᵀ β)²
```

which has the closed-form solution

```
β̂ = (Xᵀ X)⁻¹ Xᵀ y
```

scikit-learn's `LinearRegression` solves this via the singular value
decomposition (SVD) of **X**, which is numerically more stable than forming
the normal equations explicitly and also handles the rank-deficiency that
one-hot encoding can introduce.

## 12.3 The scikit-learn Pipeline

The trained object is not a bare `LinearRegression`; it is a
`Pipeline` that carries **all** preprocessing required at inference time:

```
Pipeline(
    steps=[
        ("preprocessor", ColumnTransformer([
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric_features),
            ("cat", Pipeline([
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]), categorical_features),
        ], remainder="drop")),
        ("regressor", LinearRegression()),
    ]
)
```

Implementation: [train.py](../backend/app/ml/train.py) and
[preprocessing.py](../backend/app/ml/preprocessing.py).

Design decisions baked into this pipeline:

1. **Numerical features are not standardised.** OLS is scale-invariant, so
   standardisation would not change the predictions; keeping the original
   units makes each coefficient read as *"INR of price change per one unit
   of this feature"*, which the ML Laboratory displays directly.
2. **`handle_unknown="ignore"`** means a city or locality never seen in
   training produces an all-zero one-hot block rather than a crash — the
   imputed intercept carries that prediction.
3. **Imputation inside the pipeline** guarantees that the median /
   most-frequent statistics are computed on the training fold only, so
   there is no leakage from the test split.
4. **`remainder="drop"`** makes feature selection explicit: only the
   canonical numeric and categorical features enter the model.

## 12.4 Feature encoding

| Feature | Type | Treatment | Encoded width |
| --- | --- | --- | --- |
| `area_sqft` | numeric | median imputation | 1 |
| `bedrooms` | numeric | median imputation | 1 |
| `bathrooms` | numeric | median imputation | 1 |
| `balconies` | numeric | median imputation | 1 |
| `age_years` | numeric | median imputation | 1 |
| `parking` | numeric | median imputation | 1 |
| `city` | categorical | most-frequent imputation + one-hot | 10 |
| `locality` | categorical | most-frequent imputation + one-hot | 47 |
| `property_type` | categorical | most-frequent imputation + one-hot | 5 |
| `furnishing_status` | categorical | most-frequent imputation + one-hot | 3 |

The fitted design matrix therefore has **1 + 1 + 1 + 1 + 1 + 1 + 10 + 47 +
5 + 3 = 71** columns, matching the observed `feature_names` length of 71 in
[training_result_v1.json](../models/training_result_v1.json).

`build_preprocessor` additionally allows a dataset to omit any optional
feature; the encoder width then shrinks and the model still trains. This
is what makes the pipeline genuinely dataset-agnostic — an uploaded
Kaggle CSV with a different column set is handled by the same code path.

## 12.5 Training procedure

`train_linear_regression` (in [train.py](../backend/app/ml/train.py)):

1. Select the numeric and categorical features actually usable for the
   dataframe (`available_features`).
2. Split `X, y` into **80 % train / 20 % test** with `random_state=42`.
   The 5,425-row dataset yields 4,340 training and 1,085 test rows.
3. Fit the pipeline on the training split **only**.
4. Predict on the held-out test split and compute MAE, MSE, RMSE and R².
5. Extract the expanded coefficient vector and the intercept, mapping each
   encoded column back to a readable label
   (`cat__city_Mumbai` → `city = Mumbai`).
6. Run **5-fold cross-validation on the training split** (`KFold`,
   `shuffle=True`, `random_state=42`) for a variance-aware estimate of
   generalisation.
7. Fit the three comparison algorithms on the **same** split for a fair
   comparison.

Metrics are never computed on data the model was fitted on.

## 12.6 Learned coefficients (real, from the training run)

The intercept is **₹1,132,328.41**. A selection of the learned
coefficients from the production model (v5), sorted by absolute magnitude:

| Feature | Coefficient (₹) | Direction |
| --- | --- | --- |
| `city = Mumbai` | +15,395,858.63 | positive |
| `area_sqft` | positive (per sq ft) | positive |
| `locality = ...` | ± locality premium / discount | varies |
| `age_years` | negative (depreciation) | negative |

The full set of 71 coefficients is returned by
`GET /api/model/metrics` and rendered on the ML Laboratory screen. Because
the categorical features are multiplicative in the data-generating process,
their one-hot coefficients absorb both the level shift and part of the
interaction with area — which is exactly why the fit is strong but not
perfect (R² ≈ 0.861).

> Coefficients describe learned **associations** in the (synthetic) data.
> They are not causal effects and must not be read as market rules.

## 12.7 Comparison algorithms

| Algorithm | Configuration | Role |
| --- | --- | --- |
| Multiple Linear Regression | `LinearRegression()` | **Primary / deployed** |
| Ridge Regression | `Ridge(alpha=1.0, random_state=42)` | Comparison (L2-regularised linear) |
| Decision Tree Regressor | `DecisionTreeRegressor(max_depth=12, random_state=42)` | Comparison (non-linear, single tree) |
| Random Forest Regressor | `RandomForestRegressor(n_estimators=200, max_depth=16, random_state=42, n_jobs=-1)` | Comparison (ensemble) |

Every comparison model uses the identical preprocessing pipeline and the
identical train/test split. Their measured R² values are compared in
[15-model-evaluation.md](15-model-evaluation.md). The comparison is
informational: **the production model remains MLR** regardless of the
comparison outcome, honouring the project constraint.

## 12.8 The model registry

Artefacts live in [`models/`](../models/) (path from `settings.models_path`):

```
models/
├── propintel_lr_v1.joblib … propintel_lr_v8.joblib   # fitted Pipelines
├── training_result_v1.json … v8.json                  # full TrainingResult per version
└── registry.json                                      # index + current production version
```

`registry.json` records, for every version: `version`, `artifact`,
`created_at`, `promoted`, `algorithm`, `estimator`, `metrics`,
`cross_validation_summary`, feature lists, split sizes, `trained_at`,
`training_duration_seconds`, the triggering identity, dataset provenance
(`dataset_filename`, `dataset_source_tag`, `dataset_source_label`) and the
`validation` result. Registered by
[registry.py](../backend/app/ml/registry.py) (`save_artifact`, `promote`,
`current_metadata`, `load_pipeline`).

The registry is also mirrored into the `model_versions` and
`model_metrics` database tables by
[registry_sync.py](../backend/app/services/registry_sync.py) at startup and
after each training run, so the admin screens read from the database while
inference reads from the registry file.

### Why a file registry in a stateless deployment

Some free hosting targets (e.g. Render's web-service filesystem) are
**ephemeral**: files written at run time are lost on redeploy/restart. The
project therefore **commits the trained artefact** so the service can serve
predictions immediately, while only *user* data (users, predictions, audit
logs) is written to the managed database. A retrain triggered in a hosted
environment would not persist across a restart; this limitation is stated
honestly in [deployment.md](deployment.md).

## 12.9 The promotion gate

A newly trained version is **not** made production automatically. In
[train.py](../backend/app/ml/train.py) / the training service, a candidate
is validated before promotion:

| Gate | Rule | Rationale |
| --- | --- | --- |
| Minimum quality | `r2 ≥ min_acceptable_r2` (0.5) | refuses a model that explains less than half the variance |
| No regression | relative degradation of R² vs the incumbent ≤ `max_relative_degradation` (0.1) | refuses a retrain that is materially worse than what is already live |

The result is stored as `validation = {passed, reasons, min_acceptable_r2,
max_relative_degradation}` on both the registry entry and the
`model_versions` row, and surfaced in the UI.

Observed behaviour in this repository: versions **v1–v4** were registered
with `promoted: false`, **v5** passed the gate and became
`current_version`, and **v6–v8** were again registered with
`promoted: false` (only the version explicitly promoted via the API/CLI is
current). The production metadata reports:

```json
"validation": { "passed": true, "reasons": [], "min_acceptable_r2": 0.5, "max_relative_degradation": 0.1 }
```

## 12.10 Inference path

`load_pipeline()` (registry) returns the full `Pipeline`. Inference then
proceeds in one call:

1. `build_feature_frame(payload, numeric, categorical)` assembles a
   one-row `DataFrame`, leaving absent optional fields as `NaN`.
2. `pipeline.predict(frame)` performs imputation → one-hot encoding →
   linear combination, using the *training-time* statistics stored inside
   the fitted pipeline.
3. `price_per_sqft = predicted_price / area_sqft` is derived for display.

Because all preprocessing is inside the persisted pipeline, training-time
and inference-time transformations are guaranteed to be identical — there
is no separate "transform at serving time" code path that could drift.

## 12.11 Deliberate non-goals

* No hyper-parameter search for the MLR model — there are none to tune.
* No automatic switch to a comparison model, however it scores.
* No deep learning, gradient boosting or feature engineering beyond
  one-hot encoding — outside the scope of a linear-regression study.
* No claim that the coefficients reflect real Indian market pricing: the
  training data is **SYNTHETIC** (see
  [13-data-preprocessing.md](13-data-preprocessing.md)).
