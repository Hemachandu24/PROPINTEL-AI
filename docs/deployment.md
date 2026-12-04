# Deployment Guide

> **Status: not deployed.**
> This document describes how PROPINTEL AI *is intended to be* deployed and
> how it is verified locally. No public deployment was performed or
> verified for this submission, and **no live URL is claimed**. The project
> instruction is explicit: *"Do not invent deployment URLs or claim that
> deployment succeeded without verification."* Everything below is a
> procedure, not a record of a completed deployment.

Everything in this repository has been verified **locally** on Windows with
SQLite: the backend test-suite (84 tests), the frontend test-suite
(20 tests) and the end-to-end API script (46 checks) all pass. The hosting
targets below are recommendations, not accomplishments.

## 1. Architecture recap

```
        Vercel (static SPA)              Render (FastAPI web service)
   Browser ── HTTPS ──► React SPA ── /api ──►  FastAPI  ──►  Managed PostgreSQL
                                                 │                (Supabase / Neon)
                                                 └──► Model artefact (models/*.joblib)
```

* The **frontend** is a static build (`vite build` → `frontend/dist`) and can
  be served by any static host.
* The **backend** is a long-running Python web service (Uvicorn).
* The **database** is optional in development (SQLite) and required in
  production (PostgreSQL).
* The **model artefact** is a file; see §6 for how it is handled on a
  platform whose filesystem is ephemeral.

## 2. Prerequisites

| Tool | Version used to verify | Notes |
| --- | --- | --- |
| Python | 3.14.7 (floor: 3.11+) | `python --version` |
| Node.js | v24.19.0 | `node --version` |
| npm | 11.21.2 | `npm --version` |
| Git | any recent | for the repository |
| Docker | optional | only for the local PostgreSQL container |

## 3. Configuration reference

Every setting is environment-driven (`backend/app/core/config.py`). Create
`backend/.env` from `backend/.env.example` and set:

| Variable | Purpose | Example |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy URL. **Empty → local SQLite.** | `postgresql+psycopg://user:pw@host:5432/db?sslmode=require` |
| `JWT_SECRET_KEY` | HS256 signing secret | a long random string |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `1440` |
| `CORS_ORIGINS` | Comma-separated allowed origins | `https://your-app.vercel.app` |
| `ENVIRONMENT` | `development` \| `production` \| `test` | `production` |
| `DEBUG` | Debug mode | `false` in production |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Bootstrap admin (created at first start) | change the default — it is **rejected** when `ENVIRONMENT=production` |
| `MAX_UPLOAD_MB` | Upload size limit | `25` |
| `MODELS_DIR` / `DATA_DIR` | Override artefact/data locations | `/app/models`, `/app/data` |

Frontend (Vite) — optional:

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | Absolute API base if the frontend and backend are on different hosts (default: same-origin `/api`, proxied in dev) |

> **Secrets.** `.env` files and `*.pem` / `*.key` are already in
> [`.gitignore`](../.gitignore). Never commit real secrets; the defaults in
> `config.py` are development placeholders and **must** be overridden in
> production.
>
> **Enforced, not just requested.** When `ENVIRONMENT=production`, the backend
> refuses to start while `JWT_SECRET_KEY` or `ADMIN_PASSWORD` is still the
> development default (validator in `backend/app/core/config.py`). The login
> page's seeded-admin quick-fill is also omitted from production builds.

## 4. Local run

### 4.1 Zero-config (SQLite)

```bash
# --- backend ---
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows PowerShell
pip install -r requirements.txt
python ml/train.py                # first-time: generate the SYNTHETIC dataset and train
uvicorn app.main:app --reload --port 8000
```

```bash
# --- frontend (new terminal) ---
cd frontend
npm install
npm run dev                       # http://localhost:5173  (proxies /api → :8000)
```

* API docs: `http://127.0.0.1:8000/docs`
* Health: `http://127.0.0.1:8000/api/health`
* Bootstrap admin: `admin@propintel.ai` / `Admin@12345` (change it).

If the model has not been trained, prediction endpoints return **503** and
the ML Laboratory shows no metrics — train first.

### 4.2 With PostgreSQL via Docker Compose

```bash
docker compose up -d db           # start PostgreSQL 16 only
# then run the backend against it:
cd backend
set DATABASE_URL=postgresql+psycopg://propintel:propintel@localhost:5432/propintel
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Or bring up database + backend together:

```bash
docker compose up --build         # backend on :8000, PostgreSQL on :5432
```

The compose file mounts `./models` into the container so the trained
artefact is available (`docker-compose.yml`).

## 5. Deploying

### 5.1 Push to GitHub

```bash
git init
git add .
git commit -m "PROPINTEL AI: initial implementation"
git branch -M main
git remote add origin https://github.com/<your-username>/propintel-ai-india-real-estate-prediction.git
git push -u origin main
```

Suggested repository name: **`propintel-ai-india-real-estate-prediction`**.

Before pushing, confirm the ignore rules are doing their job:

```bash
git status --ignored
```

`propintel.db`, `node_modules/`, `.env` and the dataset CSVs should **not**
be staged by default. The fitted model artefacts under `models/*.joblib`
**are** tracked (see §6); the `registry.json` and `training_result_*.json`
metadata already were.

### 5.2 Provision managed PostgreSQL (Supabase or Neon)

Either provider gives a free PostgreSQL instance and a connection string.

**Supabase:** create a project → *Project Settings → Database → Connection
string → URI*. Use the pooled connection string.

**Neon:** create a project → copy the connection string from the dashboard.

Convert the scheme to the SQLAlchemy `psycopg` dialect (the app also does
this automatically for bare `postgres://` URLs):

```
postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
```

Then, once, apply the schema:

```bash
cd backend
set DATABASE_URL=postgresql+psycopg://...
alembic upgrade head
```

### 5.3 Backend on Render

1. New → **Web Service**, connect the GitHub repository.
2. **Root directory:** `backend`.
3. **Environment:** Python 3.12 (or the `Dockerfile` — see below).
4. **Build command:** `pip install -r requirements.txt`
5. **Start command:**
   ```
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
6. **Health check path:** `/api/health`
7. **Environment variables:** `DATABASE_URL`, `JWT_SECRET_KEY`,
   `CORS_ORIGINS` (your Vercel URL), `ENVIRONMENT=production`, `DEBUG=false`,
   and changed `ADMIN_*`.

Alternatively deploy the provided image: Render can build
[`backend/Dockerfile`](../backend/Dockerfile) directly.

### 5.4 Frontend on Vercel

1. Import the repository; **Root Directory:** `frontend`.
2. **Framework preset:** Vite. **Build:** `npm run build`.
   **Output:** `dist`.
3. Environment: `VITE_API_BASE_URL` = your Render backend URL
   (or configure a rewrite from `/api/*` to the backend).
4. Deploy.

After the first deploy, set the Render `CORS_ORIGINS` to the resulting
Vercel domain and redeploy the backend, otherwise the browser will block the
cross-origin calls.

## 6. The model artefact on an ephemeral filesystem

Some free web-service hosts use an **ephemeral filesystem**: files written
at run time are lost on the next redeploy or restart. The model lives in
`models/`, which is subject to that.

**Current state of this repository:** the fitted artefacts
(`models/*.joblib`, ~6 KB each) are **committed to Git**, together with
`registry.json` and the `training_result_*.json` metadata. This means a
fresh clone — and a freshly deployed instance — can serve predictions
immediately, with **no** training step, and survives restarts. This is
option B below, chosen because the linear artefacts are tiny and it gives
the most reliable cold start.

Choose one of these approaches if you prefer otherwise:

| Option | How | Trade-off |
| --- | --- | --- |
| **B — Commit the artefact (current default)** | Already done; the files are tracked | Small binary in git; instant cold start; survives restarts |
| A — Train at build/start | Add `python ml/train.py` to the build command, or train on first boot if no artefact exists | Adds build time; deterministic (seed 42), so results are stable |
| C — External storage | Put `models/` on S3-compatible storage and set `MODELS_DIR` | Most robust; needs a bucket |

The code does not care which is chosen — `load_pipeline()` reads
`MODELS_DIR` and the registry. What must **not** be assumed is that a
*retrain triggered at run time* (through the admin ML Laboratory) will
survive a restart on such a host: the newly written `propintel_lr_v{N}.joblib`
lives on the ephemeral disk. For durable retraining, use option C, or commit
the new artefact and redeploy.

## 7. Post-deployment verification checklist

Run these against the live URLs **before** claiming success:

```bash
# 1. Backend liveness
curl https://<backend-host>/api/health
#    expect: {"status":"ok","app":"PROPINTEL AI","model_loaded":true,...}

# 2. Model is present
curl https://<backend-host>/api/model/info
#    expect: a version + metrics (503 if the artefact is missing)

# 3. A real prediction
curl -X POST https://<backend-host>/api/predict \
  -H "Content-Type: application/json" \
  -d '{"city":"Bengaluru","locality":"Whitefield","area_sqft":1450,"bedrooms":3,"bathrooms":2}'
#    expect: a numeric predicted_price_inr

# 4. Frontend loads and reaches the API
#    open https://<frontend-host>/  and confirm no CORS error in the console

# 5. Swagger
#    open https://<backend-host>/docs
```

Only after all five pass may a deployment be described as successful. Until
then, this project's deployment status is **"procedure documented, not
executed"**.

## 8. Operational notes

* **First start** creates the schema (on SQLite) and the bootstrap admin
  account, and syncs the model registry into the database.
* **Migrations** are managed by Alembic
  (`backend/alembic/versions/`); `render_as_batch=True` keeps them SQLite-
  compatible.
* **CORS** must list the exact frontend origin; a trailing slash or a
  missing `https://` will silently break the browser calls.
* **Uploads** are limited by `MAX_UPLOAD_MB` and stored under
  `data/uploads/` (git-ignored).
* **Logs** are structured JSON (see `backend/app/core/logging.py`) and are
  the first place to look if the health check fails.

## 9. Rollback

* **Backend:** Render keeps previous deploys; roll back from the dashboard.
* **Database:** schema changes arrive via Alembic; keep a dump before a
  destructive migration (`pg_dump`).
* **Model:** versioned artefacts (`propintel_lr_v{N}.joblib`) plus
  `registry.json` mean a previous model can be restored by promoting its
  version. The promotion gate (`validation.passed`) guards against shipping
  a worse model.

## 10. Honest deployment statement (for the report)

> PROPINTEL AI has been fully implemented and verified **locally**: 84
> backend tests, 20 frontend tests and 46 end-to-end API checks all pass on
> Windows with SQLite. The application is deployment-ready (container image,
> compose file, migration scripts, environment-driven configuration). No
> public deployment was performed for this submission, and no hosted URL is
> claimed; the steps in this document are provided so that a reviewer can
> deploy and verify it themselves.
