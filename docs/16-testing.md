# 16 — Testing and Verification

The project instruction is explicit: *"Implement automated tests… Do not
claim that a feature works until it has been tested."* This chapter records
what was actually executed and what the results were. Every count below
comes from a test run in this repository, not from an estimate.

Summary of the three verification layers:

| Layer | Tooling | Tests / checks | Result |
| --- | --- | --- | --- |
| Backend unit + integration | `pytest` (FastAPI `TestClient`) | **84 tests** in 9 files | all passed (exit code 0) |
| Frontend unit + component | `vitest` + Testing Library | **20 tests** in 4 files | all passed |
| End-to-end API workflow | PowerShell + `curl` | **46 checks** | 46 pass / 0 fail |

## 16.1 Backend test suite

Run:

```bash
cd backend
python -m pytest -q
```

Configuration: [`pytest.ini`](../backend/pytest.ini) —
`testpaths = tests`, `addopts = -q --strict-markers --disable-warnings`,
with a registered `slow` marker.

Tests live in [`backend/tests/`](../backend/tests/). The suite uses an
isolated SQLite database (via `conftest.py` fixtures) so it never touches
development data.

### 16.1.1 Test inventory (per file)

| File | Tests | Focus |
| --- | --- | --- |
| [test_auth.py](../backend/tests/test_auth.py) | 17 | Registration, duplicate email (409), login success/failure (401), token validation, `/me` unauthenticated (401), profile update, password change, forgot/reset flow, logout |
| [test_predictions.py](../backend/tests/test_predictions.py) | 14 | Prediction success, guest prediction not persisted, validation errors (422), compare (2–3 items; 1 item → 422), history pagination, cross-user read (403), delete (204), model-unavailable (503) |
| [test_dataset.py](../backend/tests/test_dataset.py) | 13 | Row listing, filtering, pagination, summary, options, validate (valid/invalid CSV), upload stores without activating, RBAC (403) |
| [test_validation.py](../backend/tests/test_validation.py) | 11 | Pydantic boundary validation: `area_sqft=0`/negative, missing `city`, bad types, out-of-range values, malformed compare payloads |
| [test_admin.py](../backend/tests/test_admin.py) | 9 | User list, user detail, role/active update, self-deactivation and self-demotion guards, overview shape, audit logs, audit actions, RBAC (403) |
| [test_model.py](../backend/tests/test_model.py) | 7 | `/model/info`, `/model/metrics`, `/model/history`, `/model/features`, `/model/plots`, train as admin, train as standard user (403) |
| [test_analytics.py](../backend/tests/test_analytics.py) | 6 | Overview KPIs, city aggregates, price distribution, per-user summary (authenticated and anonymous) |
| [test_reports.py](../backend/tests/test_reports.py) | 4 | PDF content type, `%PDF` magic bytes, cross-user access (403), not-found (404) |
| [test_health.py](../backend/tests/test_health.py) | 3 | Liveness, DB status, model status |
| **Total** | **84** | |

## 16.2 Frontend test suite

Run:

```bash
cd frontend
npm test          # vitest
```

| File | Focus |
| --- | --- |
| [format.test.ts](../frontend/src/test/format.test.ts) | INR lakh/crore formatting, number coercion, edge cases |
| [PropertyForm.test.tsx](../frontend/src/test/PropertyForm.test.tsx) | Form rendering, validation, submit payload shape |
| [PredictionResult.test.tsx](../frontend/src/test/PredictionResult.test.tsx) | Result rendering, formatted price, disclaimer presence |
| [Login.test.tsx](../frontend/src/test/Login.test.tsx) | Login form, validation, error display |

**Total: 20 tests.** Shared setup (jsdom, matchers) is in
[setup.ts](../frontend/src/test/setup.ts).

## 16.3 End-to-end API verification

A PowerShell script drives the **running** backend with real HTTP calls and
asserts real behaviour (not merely HTTP 200). It covers 13 sections and
**46 checks**:

| # | Section | Representative assertions |
| --- | --- | --- |
| 1 | Health & banner | `GET /api/health` → `status=ok`, `app=PROPINTEL AI`, `model_version` present |
| 2 | Registration | Register succeeds; duplicate email → **409**; short password → **422** |
| 3 | Login & token | Login succeeds; wrong password → **401**; `/auth/me` without token → **401** |
| 4 | Prediction (auth) | `POST /api/predict` returns a numeric price and a `prediction_id` |
| 5 | Prediction (guest) | Same request without a token returns `prediction_id = null` — not persisted |
| 6 | Validation | `area_sqft = 0` → **422**; missing `city` → **422**; 1-property compare → **422** |
| 7 | History | `GET /api/predictions` lists the saved row; `GET /api/predictions/{id}` returns it |
| 8 | Cross-user access | Another user reading the row → **403**; PDF of another user's row → **403** |
| 9 | Dataset | Rows, summary, options return datasets; upload as admin succeeds |
| 10 | Dataset upload RBAC | `POST /api/dataset/validate` as a standard user → **403**; invalid CSV → `valid=false` |
| 11 | ML laboratory | `GET /api/model/*` return metrics; `POST /api/model/train` promotes a new version |
| 12 | Reports | PDF starts with `%PDF`; correct `Content-Type` and `Content-Disposition` |
| 13 | Delete | `DELETE /api/predictions/{id}` → **204**; subsequent `GET` → **404** |

**Result: 46 PASS / 0 FAIL.** The script exits non-zero if any check fails.

Key real values observed during the run:

* A genuine prediction: **₹1,64,83,698** (₹11,368/sq ft) for a Bengaluru
  / Whitefield, 1,450 sq ft property.
* A real retrain that produced and **promoted** version 5:
  `r2=0.8608740222172755 rmse=4602486 cv_r2=0.8752040325213251
  n_train=4340 n_test=1085`.
* A real PDF report of **4,573 bytes** beginning with `%PDF`.

## 16.4 Frontend ↔ backend integration

Verified against the running Vite dev server with the `/api` proxy:

| Check | Result |
| --- | --- |
| `GET /` | 200, `text/html`, 1,161 bytes |
| SPA deep route `/app/predict` | 200 (client-side routing works) |
| Entry module `/src/main.tsx` | 200, 4,767 bytes |
| Brand text present on the page | yes |
| `GET /api/health` **through the proxy** | `status=ok`, `app=PROPINTEL AI`, `model_v=5` |

The last row proves the SPA and API are wired together, not merely each
running in isolation.

## 16.5 What the tests deliberately do *not* assert

To avoid over-claiming, the suite does **not**:

* Assert an exact predicted price for a fixed input (that would
  brittle-couple the tests to the model version).
* Assert any accuracy value (accuracy is measured once, in
  [15-model-evaluation.md](15-model-evaluation.md), and never hard-coded
  into a test as a "pass" gate).
* Test a live deployed environment — none has been deployed (see
  [deployment.md](deployment.md)).
* Mock the model to return a fake price: the prediction tests run the
  **real** fitted pipeline.

## 16.6 Manual / exploratory verification performed

Beyond the automated suites:

* Ran the cleaning pipeline against an intentionally malformed CSV
  (headers `foo,bar`) and confirmed the validator returns `valid=false`
  with a clear error.
* Confirmed the model registry after several retrains: version 5 is
  `current_version`, versions 1–4 and 6–8 are present with
  `promoted: false`.
* Confirmed `GET /api/dataset/options` returns all 10 cities and 47
  localities (this surfaced an environmental issue — a stale server
  process — which was fixed by restarting the backend; see §16.7).

## 16.7 Issues found and fixed during verification

Honest record of defects/environment problems the tests surfaced:

| Issue | Root cause | Resolution |
| --- | --- | --- |
| `/api/dataset/options` returned HTTP 500 | A **stale backend process** from an earlier session was still bound to port 8000 | Killed the process and restarted the server; all subsequent runs clean |
| `Invoke-RestMethod -Form` failed (PowerShell 5.1) | Older PowerShell lacks `-Form` | Switched multipart uploads to `curl.exe -F` + `ConvertFrom-Json` |
| DELETE status check mis-reported | `Invoke-RestMethod` does not throw on 204 | Rewrote the helper and used `curl.exe -w '%{http_code}'` |
| E2E script crashed on a variable name | `$PID` is **reserved** in PowerShell | Renamed the variable to `$predId` |

None of these was a defect in the application code; each was an
environment/tooling issue that the verification process correctly
identified.

## 16.8 Reproducing the verification

```bash
# Backend
cd backend
python -m pytest -q          # 84 passed

# Frontend
cd ../frontend
npm test                     # 20 passed

# End-to-end (backend must be running)
uvicorn app.main:app --host 127.0.0.1 --port 8000   # in the backend dir
# then run the E2E PowerShell script from the repo root
```

## 16.9 Traceability

| Requirement | Verified by |
| --- | --- |
| FR-1 Authentication & RBAC | `test_auth.py`, `test_admin.py`, E2E §2–3, §10 |
| FR-2 Price prediction | `test_predictions.py`, E2E §4–5 |
| FR-3 Guest prediction not persisted | E2E §5 |
| FR-4 Prediction history | `test_predictions.py`, E2E §7 |
| FR-5 Dataset explorer | `test_dataset.py`, E2E §9–10 |
| FR-6 Dataset upload (admin) | `test_dataset.py`, E2E §10 |
| FR-7 Property comparison | `test_predictions.py`, E2E §6 |
| FR-8 PDF report | `test_reports.py`, E2E §12 |
| FR-9 ML laboratory / retrain | `test_model.py`, E2E §11 |
| FR-10 Admin console | `test_admin.py`, E2E §10 |
| NFR Security (password hashing, JWT) | `test_auth.py`, code review of [security.py](../backend/app/core/security.py) |
| NFR Input validation | `test_validation.py`, E2E §6 |

See [06-requirements.md](06-requirements.md) for the requirement IDs.
