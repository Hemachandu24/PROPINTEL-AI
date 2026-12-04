# 7. System Architecture

## 7.1 Architectural overview

PROPINTEL AI is a three-tier client–server system with an explicitly layered
application tier. The distinguishing architectural decision is that the
machine-learning model is a **first-class, inspectable artefact** owned by the
application, not an external black-box service.

```mermaid
graph TB
    subgraph Client["Presentation Tier — Browser"]
        UI["React 18 + TypeScript SPA<br/>Vite · Tailwind · Recharts"]
        RP["React Router<br/>ProtectedRoute / AdminRoute"]
        AX["Axios client<br/>Bearer JWT interceptor"]
        UI --> RP
        RP --> AX
    end

    subgraph Server["Application Tier — FastAPI (Uvicorn)"]
        direction TB
        MW["Middleware<br/>CORS (configured origins) · Exception handlers · Request logging"]
        RT["API Routes<br/>auth · predict · compare · dataset · model<br/>analytics · reports · admin · health"]
        DEP["Dependencies<br/>CurrentUser · AdminUser · DbSession · OptionalUser"]
        SVC["Service Layer<br/>model_service · dataset_service · report_service<br/>audit_service · registry_sync"]
        MLL["ML Layer<br/>preprocessing · train · registry · schema · synthetic_data"]
        MW --> RT --> DEP --> SVC
        SVC --> MLL
    end

    subgraph Data["Data Tier"]
        ORM["SQLAlchemy 2.0 ORM"]
        DB[("PostgreSQL (prod)<br/>SQLite (dev/test)")]
        ART["joblib model artefacts<br/>models/*.joblib"]
        REG["Model registry<br/>models/registry.json"]
        DS["Datasets<br/>data/raw · data/processed"]
        ORM --> DB
    end

    AX -->|"HTTPS /api/* JSON"| MW
    SVC --> ORM
    MLL --> ART
    MLL --> REG
    SVC --> DS
```

## 7.2 Layer responsibilities

### 7.2.1 Presentation tier

The frontend is a single-page application. It holds no business logic that
affects the correctness of a valuation; every number it renders comes from the
API. Route guarding is implemented with two layout routes:

* `ProtectedRoute` — redirects unauthenticated visitors to `/login`, preserving
  the attempted location for post-login redirect;
* `AdminRoute` — renders only when the authenticated user's role is `admin`.

The token is held in `localStorage` under the key `propintel.token` and attached
by an Axios request interceptor. A `401` response clears the token and forces
re-authentication. No secret is embedded in frontend source.

### 7.2.2 Application tier

| Layer | Package | Responsibility |
| --- | --- | --- |
| Routing | `app/api/routes/` | Path, method, status code, dependency wiring |
| Dependencies | `app/api/deps.py` | Session provisioning, token decoding, role enforcement |
| Contracts | `app/schemas/` | Pydantic request/response models and field validation |
| Services | `app/services/` | Business logic and orchestration |
| ML | `app/ml/` | Preprocessing, training, evaluation, registry, schema, generator |
| ORM | `app/models/` | Table definitions and relationships |
| Core | `app/core/` | Settings, Argon2/JWT security, structured logging |
| Persistence | `app/database/` | Engine, session factory, declarative base and mixins |

The rule enforced throughout: **a route handler contains no business logic.**
Handlers validate, delegate to a service, and translate the result into a
response model. Consequently the prediction path used by the HTTP API is
byte-for-byte the same code path exercised by the test suite and by the CLI
trainer.

### 7.2.3 Data tier

The relational database stores users, per-user predictions, dataset metadata,
model versions, model metrics, training jobs and audit entries. Large artefacts
are deliberately **not** stored as rows:

* the trained pipeline is persisted with `joblib` as
  `models/propintel_lr_v{N}.joblib`;
* the model registry `models/registry.json` records every version, its
  promoted/not-promoted state and its measured metrics;
* per-version evaluation detail is written to `models/training_result_v{N}.json`;
* dataset contents live in `data/raw/` and `data/processed/`.

Prediction rows store only the input features, the result and the model
provenance, never dataset contents.

## 7.3 Component diagram

```mermaid
graph LR
    subgraph FE["Frontend components"]
        C1["pages/Landing"]
        C2["pages/Login · Register · ForgotPassword"]
        C3["pages/Dashboard"]
        C4["pages/Predict"]
        C5["pages/Compare"]
        C6["pages/Explorer"]
        C7["pages/DatasetExplorer"]
        C8["pages/MLLab"]
        C9["pages/History"]
        C10["pages/AdminDashboard"]
        C11["pages/Profile"]
        FE2["components/ui · layout · charts · prediction"]
    end

    subgraph API["API routers"]
        R1["/api/auth"]
        R2["/api/predict · /api/compare · /api/predictions"]
        R3["/api/dataset"]
        R4["/api/model"]
        R5["/api/analytics"]
        R6["/api/reports"]
        R7["/api/admin"]
        R8["/api/health"]
    end

    subgraph SVC["Services"]
        S1["model_service"]
        S2["dataset_service"]
        S3["report_service"]
        S4["audit_service"]
        S5["registry_sync"]
    end

    subgraph ML["ML internals"]
        M1["preprocessing.py<br/>ColumnTransformer · Pipeline"]
        M2["train.py"]
        M3["registry.py"]
        M4["schema.py"]
        M5["synthetic_data.py"]
    end

    C1 --> R8
    C2 --> R1
    C3 --> R5
    C4 --> R2
    C5 --> R2
    C6 --> R3
    C7 --> R3
    C8 --> R4
    C9 --> R2
    C10 --> R7
    C11 --> R1

    R2 --> S1
    R4 --> S1
    R3 --> S2
    R6 --> S3
    R1 --> S4
    R7 --> S4
    R3 --> S5
    R4 --> S5

    S1 --> M3
    S1 --> M1
    S2 --> M5
    S2 --> M1
    S2 --> M4
    S5 --> M3
```

## 7.4 Machine-learning pipeline architecture

The training and inference paths share exactly one preprocessing object, which is
the central correctness property of the design.

```mermaid
flowchart TD
    A["Raw CSV<br/>data/raw/synthetic_properties.csv<br/>6,180 rows"] --> B["clean_dataframe()<br/>deduplicate · IQR outlier fences<br/>median / mode imputation"]
    B --> C["Processed CSV<br/>data/processed/clean_properties.csv<br/>5,425 rows"]
    C --> D["ColumnTransformer"]
    D --> D1["Numeric branch<br/>SimpleImputer(median) + passthrough<br/>area_sqft, bedrooms, bathrooms,<br/>balconies, age_years, parking"]
    D --> D2["Categorical branch<br/>SimpleImputer(most_frequent)<br/>+ OneHotEncoder(handle_unknown='ignore')<br/>city, locality, property_type, furnishing_status"]
    D1 --> E["LinearRegression()"]
    D2 --> E
    E --> F["Pipeline fitted on 80% train split<br/>random_state=42"]
    F --> G["Metrics on 20% test split<br/>MAE · MSE · RMSE · R²"]
    F --> H["5-fold CV on train split only<br/>R² mean / std"]
    F --> I["Academic comparison<br/>Ridge · DecisionTree · RandomForest"]
    F --> J["joblib.dump<br/>models/propintel_lr_vN.joblib"]
    F --> K["registry.json<br/>+ training_result_vN.json"]
    J --> L["Inference<br/>registry.load_current().predict(row)"]
```

The single fitted `Pipeline` object contains the imputers, the encoder and the
estimator. Because the identical object is used for training and for inference,
it is structurally impossible for the preprocessing applied to a live prediction
request to differ from the preprocessing applied during training — a common
source of silent model–serving skew.

## 7.5 Request lifecycle (prediction)

```mermaid
sequenceDiagram
    autonumber
    participant U as Browser
    participant V as Vite / Axios
    participant F as FastAPI
    participant D as deps.py
    participant S as model_service
    participant R as registry.py
    participant DB as Database

    U->>V: Submit property form
    V->>F: POST /api/predict  {Bearer JWT, JSON body}
    F->>D: Resolve OptionalUser
    D->>DB: Load user by id (if token present)
    DB-->>D: User | None
    F->>F: Validate body with PredictionRequest (Pydantic)
    Note over F: 422 returned automatically on any violation
    F->>S: predict_property(features)
    S->>R: load_current()
    R-->>S: Fitted Pipeline
    S->>S: pipeline.predict(df_row)
    S->>S: compute price_per_sqft, attach model metadata
    S-->>F: prediction dict
    F->>DB: INSERT prediction row (authenticated + save=true only)
    F->>DB: INSERT audit_logs entry
    F-->>V: PredictionResponse (JSON)
    V-->>U: Render price, price/sq ft, model, metrics, disclaimer
```

## 7.6 Deployment architecture

```mermaid
graph TB
    subgraph User["End user"]
        BR["Browser"]
    end
    subgraph Vercel["Vercel (static hosting)"]
        SPA["React build<br/>dist/ · SPA rewrite"]
    end
    subgraph Render["Render (Python web service)"]
        API["FastAPI + Uvicorn<br/>/api/* · /docs · /health"]
        ART["Bundled model artefact<br/>models/*.joblib + registry.json"]
        API --- ART
    end
    subgraph Neon["Supabase / Neon"]
        PG[("PostgreSQL")]
    end
    BR --> SPA
    SPA -->|"VITE_API_BASE_URL"| API
    API -->|"DATABASE_URL (psycopg 3, SSL)"| PG
```

**Important architectural note on persistence.** Render's default filesystem is
ephemeral. The trained model artefact and the registry JSON are therefore
committed to the repository and read at start-up, so the model survives a
redeploy. Only user data — accounts, predictions, dataset metadata, audit
entries — is written to PostgreSQL, which is durable. No user data is written to
the backend's local filesystem in the deployed configuration. This is
documented as a deployment requirement in the deployment guide.

## 7.7 Cross-cutting concerns

| Concern | Mechanism |
| --- | --- |
| Configuration | `pydantic-settings`; every field overridable by environment variable; `.env` loaded from the backend root |
| Database portability | SQLAlchemy 2.0 declarative ORM; JSON columns; `postgres://` and `postgresql://` scheme rewriting to `postgresql+psycopg://` |
| Migrations | Alembic, with `render_as_batch=True` so SQLite is supported alongside PostgreSQL |
| Authentication | HS256 JWT bearer tokens; Argon2id password hashes |
| Authorisation | FastAPI dependencies (`CurrentUser`, `AdminUser`) applied at route level |
| Validation | Pydantic schemas on every request; check constraints in the database |
| Error handling | Centralised exception handlers producing consistent JSON error bodies |
| Observability | Structured logging plus an `audit_logs` table for security-relevant actions |
| Start-up | A FastAPI lifespan handler initialises the schema, seeds the bootstrap administrator and synchronises the registry into the database |
| API documentation | OpenAPI schema served by FastAPI with Swagger UI at `/docs` |
