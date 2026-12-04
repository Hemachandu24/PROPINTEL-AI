# 18 — Future Enhancements

This chapter lists the improvements that are genuinely worth making, in
rough priority order, with the reason each one matters and the honest state
of it today. Nothing here is presented as implemented.

The list is grouped by theme: data, modelling, product, engineering and
research.

## 18.1 Data and provenance

### 18.1.1 Train on real, licensed Indian transaction data

**Why.** The single largest limitation of the current system is that its
model is trained on a SYNTHETIC dataset (see
[13-data-preprocessing.md](13-data-preprocessing.md)). Every accuracy figure
is therefore a statement about the generator, not about the Indian property
market.

**What.** Obtain a licence-clear transaction dataset — for example from a
government registration portal or a commercial data provider — clean it
through the existing upload pipeline, retrain, and re-run
[15-model-evaluation.md](15-model-evaluation.md) with real numbers.

**State.** The ingestion path is ready (`POST /api/dataset/upload` +
retrain); what is missing is a legitimately usable dataset. No real dataset
is bundled, and none should be, until its licence permits redistribution.

### 18.1.2 Temporal / geo-enrichment features

**Why.** Price depends strongly on when a property is sold and what is
near it (metro access, schools, employment hubs).

**What.** Add transaction date (enabling time-based validation), and
spatial features such as distance to the city centre, to the nearest metro
station, or a geohash of the locality.

**State.** Not started. The current feature set is a conventional hedonic
specification (see [05-literature-survey.md](05-literature-survey.md) §5.5).

### 18.1.3 Robust / auditable outlier policy

**Why.** IQR fences can remove genuine expensive transactions
([05-literature-survey.md](05-literature-survey.md) §5.6, citing Rousseeuw
and Leroy).

**What.** Offer a configurable outlier policy (none / IQR / winsorising)
and record the choice in the cleaning report alongside the current counts.

**State.** The rule is already documented and its effect is reported, but it
is not user-configurable.

## 18.2 Modelling

### 18.2.1 Regularised and interaction-aware linear models

**Why.** Ridge barely changed the fit here, but on real data with
collinearity Lasso/ElasticNet and explicit interaction terms (e.g.
`area_sqft × city`) may help while remaining interpretable.

**What.** Add, as *comparison* models in the ML Laboratory: `Lasso`,
`ElasticNet`, and a `PolynomialFeatures`+`Ridge` pipeline that captures
interactions honestly.

**State.** Ridge, Decision Tree and Random Forest comparisons already exist
(see [15-model-evaluation.md](15-model-evaluation.md) §15.4); the additional
regularised variants are not implemented.

### 18.2.2 Uncertainty quantification

**Why.** A point estimate without an interval overstates precision.

**What.** Report a prediction interval (e.g. from residual quantiles or a
bootstrap of the OLS coefficients) beside each prediction, and display it in
the UI.

**State.** Not implemented. The current UI shows only a point estimate plus
a disclaimer.

### 18.2.3 Gradient-boosted trees as a second opinion

**Why.** The tree comparison already shows a materially higher R² on the
synthetic data; a gradient-boosted model (XGBoost/LightGBM) would likely do
better still.

**What.** Add as an **academic comparison** only, with SHAP explanations so
the trade-off between accuracy and interpretability can be discussed.

**State.** Not implemented; would remain a comparison, never the deployed
model, under the project's constraint.

## 18.3 Product and experience

### 18.3.1 Saved search / watch-lists

Let a user save filter combinations in the Dataset Explorer and re-run them.
**State.** Not implemented.

### 18.3.2 Map-based locality view

Render localities on an interactive map with a price intensity layer instead
of a table. **State.** Not implemented; requires geography the current
dataset lacks.

### 18.3.3 PDF report enrichment

Add a residual/confidence band, a locality comparison table and a chart to
the generated PDF. **State.** The PDF exists and is branded; enrichment is
not implemented.

### 18.3.4 Email delivery of password resets

Wire the existing `forgot-password` flow to a real email provider instead of
returning a token in the response. **State.** The flow works end-to-end but
token delivery is in-response only — a deliberate limitation for a
demonstration build with no mail provider configured.

## 18.4 Engineering and operations

### 18.4.1 Background training queue

**Why.** Retraining currently runs synchronously inside the request; on a
slow host this blocks the worker.

**What.** Move training to a background worker (Celery/RQ or FastAPI
`BackgroundTasks`) with the `training_jobs` table as the status ledger.

**State.** The `training_jobs` table and its status lifecycle
(`queued → running → completed/failed`) already exist; the worker does not.

### 18.4.2 Persistent model storage in deployment

**Why.** Some free hosting filesystems are ephemeral, so a retrain in the
hosted environment does not survive a redeploy.

**What.** Store artefacts in object storage (S3-compatible) or commit them
and use a read-only model path in production, with retraining performed
offline.

**State.** The current design commits the artefact and documents the
limitation in [deployment.md](deployment.md).

### 18.4.3 Observability

Add structured request logging, metrics (latency, error rate) and tracing.
**State.** Structured logging via `app/core/logging.py` exists; metrics and
tracing do not.

### 18.4.4 Token/refresh hardening

Move from a single access token to short-lived access tokens plus refresh
tokens, and support revocation. **State.** Not implemented; JWTs are
stateless with an expiry claim only.

## 18.5 Research extensions

### 18.5.1 Repeated / nested cross-validation

Report repeated-k-fold and nested CV to tighten the generalisation estimate
and to remove the seed-dependence noted in
[15-model-evaluation.md](15-model-evaluation.md) §15.8.

### 18.5.2 Formal assumption testing

Add Breusch–Pagan (heteroscedasticity), variance-inflation-factor
(multicollinearity) and normality tests to the ML Laboratory so the OLS
diagnostics are computed automatically rather than read off plots.

**State.** The residual scatter plot exists; formal tests are not
implemented.

### 18.5.3 Comparative study on real data

Re-run the four-algorithm comparison on a real dataset and publish the
result as the natural continuation of
[15-model-evaluation.md](15-model-evaluation.md) §15.4.

## 18.6 Explicit non-goals

The following were considered and deliberately **excluded**, to keep the
project honest about its scope:

* Real-time listing scraping — licensing, ethics and legal risk.
* Claiming the model generalises to real properties without real training
  data.
* Auto-promoting a higher-scoring non-linear model just because its R² is
  higher on synthetic data.
* Displaying market "trends" the data cannot support.

## 18.7 Priority summary

| Priority | Enhancement | Theme |
| --- | --- | --- |
| 1 | Train on real, licensed data | Data |
| 2 | Prediction intervals (uncertainty) | Modelling |
| 3 | Background training queue | Engineering |
| 4 | Persistent model storage in deployment | Engineering |
| 5 | Temporal / geo-enrichment features | Data |
| 6 | Formal OLS assumption tests | Research |
| 7 | Email delivery of password resets | Product |
| 8 | Gradient-boosted comparison + SHAP | Modelling |
| 9 | Map-based locality view | Product |
| 10 | Refresh tokens / revocation | Engineering |
