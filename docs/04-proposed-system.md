# 4. Proposed System

## 4.1 Overview

PROPINTEL AI is proposed as a self-contained, three-tier web application in which
the machine-learning model is a first-class, inspectable component rather than a
hidden service. The system comprises a single-page React frontend, a FastAPI
backend, a relational database, a persisted scikit-learn training pipeline and a
model registry that records every trained version together with its measured
evaluation metrics.

## 4.2 Architectural style

The system follows a **layered, three-tier architecture** with an explicit
service layer.

```
Presentation tier   React SPA (TypeScript, Vite, Tailwind, Recharts)
        │  HTTPS / JSON, Bearer JWT
Application tier    FastAPI  →  routes → services → ML registry
        │  SQLAlchemy 2.0 ORM
Data tier           PostgreSQL (production) / SQLite (development)
                    + joblib model artefacts + JSON model registry
```

The application tier is itself layered:

| Layer | Responsibility |
| --- | --- |
| `app/api/routes/` | HTTP concerns only: routing, status codes, dependency injection |
| `app/schemas/` | Pydantic request/response contracts and validation |
| `app/services/` | Business logic: prediction, dataset, model, reports, audit |
| `app/ml/` | Preprocessing, training, registry, dataset schema, generator |
| `app/models/` | SQLAlchemy ORM entities |
| `app/core/` | Configuration, security, logging |
| `app/database/` | Engine, session factory, declarative base |

A route handler never performs business logic directly; it delegates to a
service. This keeps the prediction path identical whether it is reached from the
HTTP API, the CLI trainer or a test.

## 4.3 Proposed functional modules

### 4.3.1 Landing and marketing module

A public page presenting the product, the heading *"Discover the True Value of
Every Property."*, the prediction technology, the feature set, the workflow, the
ML methodology and **measured** dataset and model statistics read from the API.
No invented market statistics are displayed.

### 4.3.2 Identity and access module

* Registration with a validated full name, unique email and a password meeting
  length and composition rules.
* Login issuing a signed HS256 JWT access token.
* Logout, profile update and password change.
* Forgot-password / reset-password workflow with a short-lived, purpose-scoped
  reset token.
* Two roles: `admin` and `user`. Administrative routes are guarded by a
  dependency that rejects non-administrators with HTTP 403.

### 4.3.3 Prediction module

* `POST /api/predict` accepts the property attributes and returns the predicted
  price, the predicted price per square foot, the input features echoed back,
  the model identity and version, the model's evaluation metrics, the dataset
  provenance label, the timestamp and the valuation disclaimer.
* The result is produced by deserialising the persisted pipeline and calling
  `predict`; there is no fallback to a hard-coded value.
* For an authenticated caller with `save: true`, the prediction row is persisted
  against that user, so the history, comparison and PDF report features all
  operate on real stored records.

### 4.3.4 Comparison module

`POST /api/compare` accepts two or three properties, predicts each with the same
pipeline, and returns the results plus derived facts: the cheapest and most
expensive property, the average predicted price and the spread.

### 4.3.5 Exploration module

An Indian real-estate explorer restricted to values actually present in the
loaded dataset. Filter option lists are served by `GET /api/dataset/options`, so
a city or locality that is not in the data can never be offered in the UI. The
module presents city-level average price and average price per square foot
charts, a city summary table and a searchable, paginated property table.
Geographic coordinates are not part of the dataset, so the explorer
deliberately uses charts and tables instead of fabricated map pins.

### 4.3.6 Dataset-management module

* A dataset overview: record count, column count, duplicate rows, total missing
  cells, per-column data type, non-null count, missing percentage, unique count
  and the column's role (target / feature).
* A paginated, searchable CSV preview.
* An administrator upload flow in two stages: **validate** (dry run that reports
  detected columns, required-column errors, non-numeric target warnings and a
  cleaning preview) and **upload** (which persists the raw file, cleans it, and
  optionally makes it the active training dataset).
* A flexible column-mapping layer so that a dataset whose column names differ
  from the canonical names can still be used.

### 4.3.7 Machine-Learning Laboratory

* Dataset information, feature and target selection, training and test sizes.
* Coefficients with a plain-language feature label, the raw encoded feature name
  and the coefficient direction.
* Intercept, MAE, MSE, RMSE, R² and five-fold cross-validation results.
* Charts for actual versus predicted values, residuals, feature coefficients and
  the price distribution.
* An academic comparison against Ridge Regression, a Decision Tree Regressor and
  a Random Forest Regressor on the identical split, with the linear model marked
  as primary.
* An administrator-only retraining action that creates a new model version,
  evaluates it, and commits it to production only if it clears a documented
  validation gate.

### 4.3.8 Prediction-history module

Per-user listing with pagination, free-text search and a city filter; a detail
view; deletion of the user's own records only; and a PDF export for any single
prediction.

### 4.3.9 Administrative module

An overview of users, predictions, dataset, model versions, training jobs,
top predicted cities and application health; a user-management table with role
and activation controls (with self-demotion and self-deactivation blocked); and
a filterable audit trail.

### 4.3.10 Reporting module

Server-side PDF generation containing PROPINTEL AI branding, the property
details, the predicted price, the price per square foot, the model used, the
prediction date, the model's evaluation information and the valuation
disclaimer.

## 4.4 The model-promotion gate

A distinguishing feature of the proposed system is that retraining does **not**
silently replace the production model. A newly trained candidate is promoted
only when `model_service.validate_candidate` confirms that:

* the candidate's R² is at least `min_acceptable_r2` (0.5), and
* the candidate does not degrade relative to the currently promoted model by
  more than `max_relative_degradation` (10%).

Otherwise the version is still registered and its artefacts are still written,
but it is marked `promoted: false` and the running production model is left
untouched. The registry records the gate thresholds and the pass/fail reasons for
every version, so the decision is auditable.

## 4.5 Advantages over the existing system

1. **Transparency.** The algorithm is Multiple Linear Regression, its
   coefficients and intercept are displayed, and the model's held-out error is
   published inside the product.
2. **Reproducibility.** The dataset is generated from a seeded, documented
   generator; the split uses `random_state=42`; dependencies are pinned.
3. **Batch operations.** Prediction, three-way comparison, history, PDF export
   and administrative review are unified in one application.
4. **Dataset replaceability.** The pipeline is dataset-agnostic and the column
   mapping is configurable, so a real dataset can be substituted with no code
   change.
5. **Safety.** Argon2id password hashing, JWT bearer authentication, role-based
   authorisation, server-side input validation, an audit log and a guarded model
   promotion gate.
6. **Honesty.** Synthetic data is labelled synthetic in every artefact; no
   metric is hard-coded; no deployment is claimed without verification.

## 4.6 Deliberate non-goals

* The system does not attempt to infer or display any market statistic that is
  not derivable from the loaded dataset.
* It does not use a non-linear model in production, even though tree ensembles
  score higher on the synthetic data, because the project requires Multiple
  Linear Regression to remain the primary prediction algorithm.
* It does not use a temporary filesystem for user data that must survive a
  restart; predictions live in the database.
