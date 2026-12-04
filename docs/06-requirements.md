# 6. Software and Hardware Requirements

## 6.1 Development environment actually used

The versions below are the versions present in the working environment in which
the project was built, tested and verified. They are recorded because they are
what the reported metrics were produced with.

| Component | Version observed |
| --- | --- |
| Python | 3.14.7 (project requires 3.11+) |
| Node.js | v24.19.0 |
| npm | 11.21.2 |
| Operating system | Windows 10/11 (PowerShell) |
| Database | SQLite (development default) |

> The backend `.venv` in this repository was created with the Python interpreter
> available on the development machine. The code targets **Python 3.11 or newer**;
> no 3.11-specific-only syntax is relied upon, but 3.11+ is the supported floor
> stated in the project brief.

## 6.2 Software requirements

### 6.2.1 Backend runtime and libraries

| Package | Role |
| --- | --- |
| Python 3.11+ | Backend language runtime |
| FastAPI | HTTP API framework |
| Uvicorn | ASGI server |
| Pydantic v2 + pydantic-settings | Request/response validation and configuration |
| SQLAlchemy 2.0 | ORM |
| Alembic | Database migrations |
| psycopg (v3) | PostgreSQL driver |
| python-jose / PyJWT (as pinned) | JWT encode/decode |
| argon2-cffi | Argon2id password hashing |
| reportlab | PDF valuation report generation |
| email-validator | Email field validation |

Exact pins are in `backend/requirements.txt`.

### 6.2.2 Machine-learning libraries

| Package | Role |
| --- | --- |
| scikit-learn | `Pipeline`, `ColumnTransformer`, `OneHotEncoder`, `SimpleImputer`, models and metrics |
| pandas | Dataframe loading, cleaning, grouping and JSON serialisation |
| NumPy | Numerical arrays and the seeded random generator |
| joblib | Model artefact persistence |
| matplotlib | Training-time evaluation figures |
| seaborn | Statistical figure styling |

### 6.2.3 Frontend

| Package | Role |
| --- | --- |
| React 18 | UI library |
| TypeScript 5 | Static typing |
| Vite 5 | Dev server and production bundler |
| Tailwind CSS 3 | Utility-first styling |
| shadcn/ui-style components | Accessible UI primitives implemented in-project |
| Recharts | Charts |
| Lucide React | Icon set |
| React Router 6 | Client-side routing and protected routes |
| React Hook Form | Form state |
| Zod | Client-side schema validation |
| Axios | HTTP client |
| Sonner | Toast notifications |
| Vitest + Testing Library + jsdom | Unit and component tests |

Exact pins are in `frontend/package.json`.

### 6.2.4 Database and tooling

| Component | Role |
| --- | --- |
| PostgreSQL 14+ (Supabase or Neon) | Production database |
| SQLite 3 | Zero-configuration development and test database |
| Alembic | Schema migration tooling |
| Git | Version control |
| Docker / Docker Compose (optional) | Containerised local run |

## 6.3 Hardware requirements

### 6.3.1 Development machine (used to build and verify this project)

| Resource | Minimum | Recommended |
| --- | --- | --- |
| Processor | Dual-core x86-64 | Quad-core x86-64 |
| RAM | 4 GB | 8 GB or more |
| Free disk | 2 GB | 5 GB or more |
| Display | 1366 × 768 | 1920 × 1080 |
| Network | Required for dependency installation | Broadband |

The reported training run over 5,425 records with 71 encoded features completes in
seconds; no GPU is required at any point.

### 6.3.2 Deployment targets

| Tier | Requirement |
| --- | --- |
| Frontend (Vercel) | Static hosting; no server compute |
| Backend (Render) | A Python web-service instance with at least 512 MB RAM; the scikit-learn import plus one model artefact fits comfortably within that |
| Database (Supabase / Neon) | A free-tier PostgreSQL instance is sufficient for a demonstration workload |

## 6.4 Software requirements traceability

Each requirement in the project brief maps to an implemented artefact:

| Requirement | Implementation |
| --- | --- |
| Property price prediction | `POST /api/predict`, `app/services/model_service.py` |
| Multiple Linear Regression primary | `app/ml/train.py`, `LinearRegression` in the pipeline |
| Property characteristic analysis | `/api/model/metrics` coefficients, `/api/analytics/price-distribution` |
| City/locality comparison | `/api/analytics/cities`, `/api/dataset/options` |
| Real measured evaluation | `models/training_result_v*.json`, `/api/model/metrics` |
| Per-user prediction history | `predictions` table, `/api/predictions` |
| Downloadable valuation report | `app/services/report_service.py`, `/api/reports/prediction/{id}` |
| Administration dashboard | `/api/admin/*`, `AdminDashboard.tsx` |
| Dataset management and retraining | `/api/dataset/upload`, `POST /api/model/train` |
| Public deployability | Dockerfile, `docker-compose.yml`, `.env.example`, deployment guide |

## 6.5 Port and service configuration

| Service | Default |
| --- | --- |
| FastAPI backend | `http://127.0.0.1:8000` |
| Swagger UI | `http://127.0.0.1:8000/docs` |
| React dev server | `http://localhost:5173` |
| Vite dev proxy | `/api` → `http://127.0.0.1:8000` |

## 6.6 Environment variables

All secrets are supplied through environment variables; see
`backend/.env.example` and `frontend/.env.example`. Relevant variables include the
database URL, the JWT secret and algorithm, the access-token lifetime, the
comma-separated CORS origin list, the bootstrap administrator's email, password
and display name, the maximum upload size, and the optional model and data
directory overrides. In production the environment indicator must be set to
`production`, which suppresses the development-only password-reset token echo.
