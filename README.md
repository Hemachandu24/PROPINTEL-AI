# PROPINTEL AI

**India Real Estate Price Prediction & Intelligent Property Analytics Platform**

A production-quality, full-stack machine-learning application that predicts
residential property prices in India from a hedonic feature set, using
**Multiple Linear Regression** as its primary and deployed algorithm, and
exposes the whole model lifecycle — dataset, training, evaluation,
registry and retraining — through a web UI.

> **Data provenance — please read.**
> The bundled dataset is **SYNTHETIC**. A licence-clear, downloadable Indian
> property-transaction dataset could not be obtained automatically in the
> build environment (public datasets such as Kaggle's require an
> authenticated account). The project therefore ships a documented,
> reproducible generator so the entire ML pipeline is genuinely trainable
> and demonstrable. **The data does not describe real Indian property
> transactions and is never presented as if it did.** Real data can be
> uploaded and used to retrain through the Dataset Explorer.

---

## Table of contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Quick start](#quick-start)
- [Project structure](#project-structure)
- [The machine-learning model](#the-machine-learning-model)
- [Measured results](#measured-results)
- [Testing](#testing)
- [Documentation](#documentation)
- [Security and credentials](#security-and-credentials)
- [Deployment](#deployment)
- [Honest limitations](#honest-limitations)
- [Licence](#licence)

---

## Features

- **Price prediction** — single-property valuation with a documented
  disclaimer, for guests and signed-in users alike.
- **Property comparison** — two or three properties side by side, with a
  chart of the spread.
- **Market explorer** — city- and locality-level price analytics computed
  live from the dataset.
- **Dataset explorer** — a paginated, filterable view of the dataset plus a
  full cleaning report (missing cells, duplicates, removed outliers).
- **Dataset upload (admin)** — validate and activate a CSV with automatic
  column detection and a manual mapping override.
- **ML Laboratory** — metrics, cross-validation, coefficient tables,
  diagnostic charts and a one-click retrain guarded by a promotion gate.
- **Prediction history** — a user's saved valuations with PDF download.
- **Admin console** — user management, system overview and an audit log.
- **Authentication & RBAC** — Argon2id password hashing, HS256 JWTs, and
  admin/user roles enforced on the server.
- **PDF valuation reports** — branded, generated on demand with ReportLab.

## Architecture

Three-tier, layered:

```
React SPA  ──HTTP/JSON──►  FastAPI (routes → services → ML)  ──SQLAlchemy──►  PostgreSQL / SQLite
```

- **Frontend:** React 18 + TypeScript + Vite, Tailwind CSS, react-router,
  Recharts.
- **Backend:** FastAPI, Uvicorn, SQLAlchemy 2.0, Alembic, Pydantic v2.
- **ML:** scikit-learn `Pipeline` (imputer + one-hot + OLS), joblib
  artefacts, a JSON registry and a promotion gate.
- **Database:** one schema for both SQLite (dev) and PostgreSQL (prod).

See [`docs/07-system-architecture.md`](docs/07-system-architecture.md) for
Mermaid diagrams of the architecture, component view, ML pipeline,
request sequence and deployment topology.

## Tech stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, react-router-dom, Recharts, lucide-react, Vitest, Testing Library |
| Backend | FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, Alembic, PyJWT, argon2-cffi, ReportLab |
| Machine learning | scikit-learn, pandas, NumPy, joblib, matplotlib, seaborn |
| Database | SQLite (development), PostgreSQL (production) |
| Tooling | pytest, httpx, Docker, docker-compose |

## Quick start

Prerequisites: **Python 3.11+** (verified on 3.14) and **Node.js 18+**
(verified on 24).

### Windows: one double-click (no terminal needed)

Double-click **`start.bat`** in the project root. On first run it creates the
Python environment, installs the packages and starts both servers; after that
it just starts and opens <http://localhost:5173>. Close the two
`PROPINTEL AI` console windows to stop it.

Admin login: `admin@propintel.ai` / `Admin@12345`.

**Or start the two servers manually:**

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows;  source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt

# Optional: regenerate the SYNTHETIC dataset and retrain the model.
# The trained artefacts are committed, so a fresh clone already serves
# predictions; run this only to reproduce the training from scratch.
python ml/train.py

# Run the API
uvicorn app.main:app --reload --port 8000
```

- Swagger UI: <http://127.0.0.1:8000/docs>
- Health: <http://127.0.0.1:8000/api/health>
- Bootstrap admin: `admin@propintel.ai` / `Admin@12345` — **change it**.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173  (proxies /api → :8000)
```

### 3. Or run the whole stack with Docker

```bash
docker compose up --build         # backend on :8000, PostgreSQL on :5432
```

Configuration is environment-driven; copy
[`backend/.env.example`](backend/.env.example) to `backend/.env` and adjust.

## Project structure

```
propintel-ai/
├── frontend/                 # React + TypeScript SPA
│   ├── src/{components,pages,contexts,hooks,lib,services,types,test}/
│   └── vite.config.ts, tailwind.config.js, package.json
├── backend/                  # FastAPI service
│   ├── app/
│   │   ├── api/routes/       # auth, predictions, dataset, analytics, model, reports, admin, health
│   │   ├── core/             # config, security, logging
│   │   ├── models/           # SQLAlchemy ORM (8 tables)
│   │   ├── schemas/          # Pydantic request/response models
│   │   ├── services/         # business logic (dataset, model, report, audit, registry sync)
│   │   ├── ml/               # synthetic_data, schema, preprocessing, train, registry
│   │   ├── database/         # base, session
│   │   └── main.py
│   ├── alembic/              # migrations
│   ├── tests/                # 84 pytest tests across 9 files
│   ├── Dockerfile, requirements.txt, pytest.ini, .env.example
├── ml/                       # ml/train.py, ml/evaluate.py (offline scripts)
├── data/                     # raw/, processed/, uploads/  (CSV git-ignored)
├── models/                   # registry.json, training_result_v*.json, *.joblib
├── docs/                     # the 19 academic documents + deployment.md
├── screenshots/              # UI captures
├── docker-compose.yml
├── LICENSE
└── README.md
```

## The machine-learning model

**Primary algorithm: Multiple Linear Regression (OLS).**

```
pricê = β0
      + Σ βᵢ · (numeric featureᵢ)
      + Σ βⱼ · 1[city = c]
      + Σ βₖ · 1[locality = l]
      + Σ βₘ · 1[property_type = t]
      + Σ βₙ · 1[furnishing = f]
```

The model is a scikit-learn `Pipeline`:

```
ColumnTransformer(
    numeric  →  SimpleImputer(median)
    category →  SimpleImputer(most_frequent) → OneHotEncoder(handle_unknown="ignore")
)  →  LinearRegression()
```

Numerical features are deliberately **not** standardised, so each
coefficient reads directly as *"INR of price change per unit of feature"*.

- **Features:** 6 numeric (`area_sqft`, `bedrooms`, `bathrooms`,
  `balconies`, `age_years`, `parking`) + 4 categorical one-hot encoded
  (`city`, `locality`, `property_type`, `furnishing_status`) → **71 columns**.
- **Target:** `price_inr`.
- **Comparison-only models** (never deployed): Ridge, Decision Tree,
  Random Forest.
- **Promotion gate:** a new version is promoted only if
  `r2 ≥ 0.5` **and** it does not degrade R² by more than 10 % versus the
  incumbent.

Full detail: [`docs/12-algorithm-implementation.md`](docs/12-algorithm-implementation.md).

## Measured results

All figures below were read from the trained artefacts in
[`models/`](models/) — none is hard-coded.

| Metric | Value |
| --- | --- |
| Dataset | 5,425 rows (SYNTHETIC), 11 columns, 71 encoded features |
| Split | 4,340 train / 1,085 test (80/20, seed 42) |
| MAE | ₹31,72,886.04 |
| RMSE | ₹46,02,485.76 |
| **R² (test)** | **0.8608740222172755** |
| Cross-validation R² (5-fold) | 0.8752040325213251 ± 0.004608555561842717 |

Algorithm comparison (same split, same preprocessing):

| Model | R² |
| --- | --- |
| Multiple Linear Regression *(deployed)* | 0.8608740222172755 |
| Ridge Regression | 0.8609623366752167 |
| Decision Tree Regressor | 0.9200660744248619 |
| Random Forest Regressor | 0.9475637388084791 |

The non-linear models score higher **because the synthetic generator is
multiplicative**, which a tree can model directly and a linear model cannot.
That is an expected, explained result — and the deployed model remains MLR
by design. Full discussion:
[`docs/15-model-evaluation.md`](docs/15-model-evaluation.md).

## Testing

| Suite | Command | Result |
| --- | --- | --- |
| Backend (84 tests, 9 files) | `cd backend && python -m pytest -q` | all pass |
| Frontend (20 tests, 4 files) | `cd frontend && npm test` | all pass |
| End-to-end API (46 checks) | PowerShell + `curl` against a running backend | 46 pass / 0 fail |

Details, including what the tests deliberately do *not* assert:
[`docs/16-testing.md`](docs/16-testing.md).

## Documentation

The full academic documentation set lives in [`docs/`](docs/):

| # | Document |
| --- | --- |
| 01 | [Abstract](docs/01-abstract.md) |
| 02 | [Problem Statement](docs/02-problem-statement.md) |
| 03 | [Existing System](docs/03-existing-system.md) |
| 04 | [Proposed System](docs/04-proposed-system.md) |
| 05 | [Literature Survey](docs/05-literature-survey.md) |
| 06 | [Requirements](docs/06-requirements.md) |
| 07 | [System Architecture](docs/07-system-architecture.md) |
| 08 | [UML Diagrams](docs/08-uml-diagrams.md) |
| 09 | [Database Design](docs/09-database-design.md) |
| 10 | [ER Diagram](docs/10-er-diagram.md) |
| 11 | [API Documentation](docs/11-api-documentation.md) |
| 12 | [Algorithm Implementation](docs/12-algorithm-implementation.md) |
| 13 | [Data Preprocessing](docs/13-data-preprocessing.md) |
| 14 | [Data Dictionary](docs/14-data-dictionary.md) |
| 15 | [Model Evaluation](docs/15-model-evaluation.md) |
| 16 | [Testing](docs/16-testing.md) |
| 17 | [User Interface](docs/17-user-interface.md) |
| 18 | [Future Enhancements](docs/18-future-enhancements.md) |
| 19 | [References](docs/19-references.md) |
| 20 | [Code Walkthrough](docs/20-code-walkthrough.md) |
| — | [Deployment Guide](docs/deployment.md) |

## Security and credentials

This project ships **no real secrets** — only clearly-labelled development
placeholders. Before a *public* deployment you must replace them:

| Setting | Development default | What to do before going public |
| --- | --- | --- |
| `JWT_SECRET_KEY` | `dev-only-insecure-secret-change-me` | set a long random value: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ADMIN_PASSWORD` | `Admin@12345` | set your own strong password |
| `DATABASE_URL` | empty (local SQLite) | point at your PostgreSQL database |

Safety rails already in place:

- With `ENVIRONMENT=production`, the backend **refuses to start** while
  `JWT_SECRET_KEY` or `ADMIN_PASSWORD` is still the development default
  (validator in `backend/app/core/config.py`).
- The login page's "seeded administrator" quick-fill renders in
  **development builds only** — it never appears on a deployed website.
- `.env` files, databases, logs and `node_modules` are all git-ignored, and
  none are committed.

## Deployment

The application is deployment-ready (Docker image, compose file, Alembic
migrations, environment-driven config). **No public deployment was
performed or verified for this submission, and no live URL is claimed.**
Step-by-step instructions for GitHub, Vercel (frontend), Render (backend)
and Supabase/Neon (PostgreSQL) are in
[`docs/deployment.md`](docs/deployment.md).

## Honest limitations

- The model is trained on **synthetic** data; its accuracy figures describe
  the generator, not the Indian property market.
- The synthetic price formula is multiplicative, so the linear model cannot
  match a tree ensemble's R² — reported rather than hidden.
- No prediction intervals are provided; each output is a point estimate
  accompanied by a disclaimer.
- The fitted model artefacts are committed, so deployments start cold
  instantly; but a retrain triggered at run time does not survive a restart
  on hosts with an ephemeral filesystem (see the deployment guide).
- No deployment has been verified.

## Licence

Released under the [MIT Licence](LICENSE).

---

*Primary algorithm: **Multiple Linear Regression**. All reported metrics are
computed on a held-out test split and read from the trained artefacts; no
accuracy number in this repository is hard-coded.*
