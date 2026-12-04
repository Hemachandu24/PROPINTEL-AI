# 1. Abstract

## PROPINTEL AI — India Real Estate Price Prediction & Intelligent Property Analytics Platform

### 1.1 Overview

PROPINTEL AI is a full-stack machine-learning web application that estimates the
value of residential property in India. A user supplies a small set of property
attributes — city, locality, property type, built-up area in square feet,
bedrooms, bathrooms, balconies, building age, furnishing status and parking
availability — and the system returns an estimated price in Indian Rupees along
with an estimated price per square foot.

The prediction is produced by a **Multiple Linear Regression (MLR)** model that
is trained inside the application itself. The model, its preprocessing pipeline,
its evaluation metrics and its full training history are inspectable from the
product's own user interface, so the estimate is never a black box.

### 1.2 Motivation

Residential property pricing in India is unusually opaque. Asking prices are
quoted per square foot, but the effective rate varies by city, by locality
within a city, by property type, by age and by furnishing level. Buyers and
sellers routinely compare listings using nothing more than a headline rate per
square foot, which ignores the interaction between these factors. A transparent,
explainable regression model is a good fit for this problem because its
coefficients can be read directly and explained to a non-technical user.

### 1.3 What the system does

The delivered application implements:

* a public marketing landing page describing the platform and its methodology;
* secure account registration, login, logout and a password-reset workflow;
* a personal dashboard summarising the dataset, the model and recent activity;
* a property price prediction form with server-side validation;
* a side-by-side comparison of up to three properties;
* an Indian real-estate explorer for browsing the loaded dataset by city,
  locality, property type and price range;
* a dataset explorer with column statistics, missing-value and duplicate
  statistics, a CSV preview and an administrator CSV upload flow with column
  mapping and validation;
* a Machine-Learning Laboratory exposing coefficients, intercept, MAE, MSE,
  RMSE, R², five-fold cross-validation results, residuals and an academic
  comparison against three alternative regressors;
* a searchable, filterable prediction history that can be exported to PDF;
* a separate, role-protected administrator area for user management, dataset
  management and model retraining;
* downloadable, professionally formatted PDF valuation reports.

### 1.4 Machine-learning approach

Multiple Linear Regression is the **primary and default** algorithm. The model is
built as a single scikit-learn `Pipeline` containing a `ColumnTransformer` that
median-imputes and passes through the six numerical features and
most-frequent-imputes and one-hot-encodes the four categorical features. The
pipeline is trained on an 80/20 train–test split with `random_state=42` and is
persisted with `joblib`.

For academic comparison only, Ridge Regression, a Decision Tree Regressor and a
Random Forest Regressor are trained on the identical split. They are reported
alongside the primary model but the production prediction endpoint always uses
the linear model.

### 1.5 Data provenance — an explicit disclosure

**The dataset shipped with this project is SYNTHETIC.** A legitimate,
licence-clear Indian property transaction dataset could not be downloaded
automatically in the development environment, because the principal candidate
sources require an authenticated account and an interactive licence acceptance.

Rather than misrepresent invented figures as market data, the project ships a
fully documented, reproducible generator
(`backend/app/ml/synthetic_data.py`, `seed = 42`) that produces a dataset with a
realistic multiplicative price structure and deliberately injected
data-quality defects (missing values, exact duplicates and outliers). Every
artefact — the dataset metadata file, every API response, every chart and every
document in this folder — carries the tag `SYNTHETIC`.

The preprocessing and training pipeline is dataset-agnostic. An administrator
can upload a real CSV through the Dataset Explorer, map its columns, and retrain
the model from the ML Laboratory without any code change. The measured metrics
below therefore describe the model's behaviour on the synthetic dataset and must
not be interpreted as evidence about the real Indian property market.

### 1.6 Measured results

All figures below are read from the persisted training artefact
`models/training_result_v1.json` and the model registry `models/registry.json`.
They are reproduced by `/api/model/metrics`; none of them is hard-coded in the
source.

| Quantity | Value |
| --- | --- |
| Algorithm | Multiple Linear Regression (`LinearRegression`) |
| Records used for training | 5,425 |
| Engineering features after one-hot encoding | 71 |
| Training / test split | 4,340 / 1,085 (80% / 20%, `random_state=42`) |
| Intercept | 1,132,328.41 |
| MAE | ₹31,72,886.04 |
| MSE | 2.1182875153 × 10¹³ |
| RMSE | ₹46,02,485.76 |
| R² (test set) | 0.8608740222172755 |
| 5-fold CV R² (training split) | 0.8752040325213251 ± 0.004608555561842717 |

The R² of 0.8609 means the model explains approximately 86.1% of the variance in
the held-out test prices. The cross-validation mean (0.8752) is close to the
test score, which indicates the model is not overfitted to the training split.

### 1.7 Comparison algorithms (academic only)

| Model | R² | RMSE (₹) | MAE (₹) |
| --- | --- | --- | --- |
| Multiple Linear Regression (**primary**) | 0.8608740222172755 | 46,02,485.76 | 31,72,886.04 |
| Ridge Regression | 0.8609623366752167 | 46,01,024.74 | 31,69,712.73 |
| Decision Tree Regressor | 0.9200660744248619 | 34,88,621.95 | 22,62,073.39 |
| Random Forest Regressor | 0.9475637388084791 | 28,25,557.81 | 17,82,248.73 |

The tree ensembles score higher because the synthetic generator deliberately
introduces multiplicative interactions between `area_sqft` and the categorical
features, which an additive linear model can only approximate. This is expected
and is discussed in [15-model-evaluation.md](15-model-evaluation.md). The
production model deliberately remains the linear one, in line with the project
requirement that Multiple Linear Regression be the primary algorithm.

### 1.8 Verification status

* Backend test suite: **84 tests across 9 files, all passing** (`pytest`).
* Frontend test suite: **20 tests across 4 files, all passing** (`vitest`).
* End-to-end API verification: **46 checks, all passing**, exercised against a
  live FastAPI server with a live SQLite database and the real trained model.
* Frontend production build: successful (`tsc --noEmit` clean, Vite build OK).
* Frontend↔backend integration: Vite dev server serves the application and
  proxies `/api/*` to the FastAPI backend.

### 1.9 Scope and limitations

The application is a complete, working full-stack system. It is **not** a
production valuation service. Specifically:

* the shipped dataset is synthetic, not real market data;
* the model is a linear approximation and its estimates carry an RMSE of about
  ₹46 lakh on the synthetic test set;
* output is an academic statistical estimate and must not be used as a
  substitute for a professional appraisal, legal advice or a bank valuation;
* PostgreSQL deployment, Vercel/Render deployment and public hosting require
  credentials that are not available in the development environment. The code,
  migrations, environment templates and step-by-step instructions are provided,
  but no deployment has been performed or verified, and no deployment URL is
  claimed anywhere in this project.
