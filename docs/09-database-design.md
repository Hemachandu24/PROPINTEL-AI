# 09 — Database Design

PROPINTEL AI persists everything that must survive a restart in a single
relational schema: users, their profile data, every saved prediction, the
dataset register, the model registry mirrored in the database, training
jobs and an audit trail.

The schema is defined once, in
[models.py](../backend/app/models/models.py), using the SQLAlchemy 2.0
declarative style (`Mapped[...]` / `mapped_column`). The same models run
unchanged on **SQLite** (development / offline demonstration) and
**PostgreSQL** (production), because no SQLite-specific or
PostgreSQL-specific constructs are used:

* JSON payloads use the portable `sqlalchemy.JSON` type.
* Timestamps use `DateTime(timezone=True)` and the application writes
  timezone-aware UTC values (`utcnow()` in
  [base.py](../backend/app/database/base.py)).
* Schema creation and migrations are driven by Alembic with
  `render_as_batch=True`, which SQLite requires for `ALTER TABLE`.

## 9.1 Design principles

| Principle | How it is honoured |
| --- | --- |
| Normalisation | Reference data (dataset, model version, user) is stored once and referenced by foreign key; no table duplicates another table's payloads. |
| Referential integrity | Every non-root table has a `ForeignKey` with an explicit `ondelete` policy (`CASCADE` or `SET NULL`). |
| Auditable history | Predictions, model versions and audit logs are append-mostly: they record *what happened*, not just current state. |
| Least data | Passwords are stored only as Argon2id hashes; predictions store the *inputs and the result*, never dataset rows. |
| Query performance | Hot predicates are indexed (see §9.4). |
| Portability | One schema, two engines; a single Alembic revision creates it. |

## 9.2 Entity overview

Eight tables are defined:

| # | Table | Purpose | Cardinality anchor |
| --- | --- | --- | --- |
| 1 | `users` | Accounts, role, activation state | root |
| 2 | `user_profiles` | Optional extended profile (1:1 with a user) | 1 → 1 |
| 3 | `predictions` | Saved valuations (input features + result) | * → 1 user |
| 4 | `datasets` | Register of every dataset the app has seen (synthetic or uploaded) | root |
| 5 | `model_versions` | Registry of trained models, one row per version | * → 1 dataset |
| 6 | `model_metrics` | Evaluation metrics / coefficients for one version | 1 → 1 |
| 7 | `training_jobs` | History of training runs and their outcome | * → 1 user, 1 version, 1 dataset |
| 8 | `audit_logs` | Security-relevant event trail | * → 1 user |

## 9.3 Table specifications

### 9.3.1 `users`

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `id` | Integer PK | no | autoincrement |
| `email` | String(255) | no | **unique**, indexed; stored lower-cased |
| `hashed_password` | String(255) | no | Argon2id hash — never plain text |
| `full_name` | String(150) | no | |
| `role` | String(20) | no | indexed; `CheckConstraint ck_users_role`: `IN ('admin','user')` |
| `is_active` | Boolean | no | default `true`; `false` blocks login |
| `last_login_at` | DateTime(tz) | yes | updated on successful login |
| `created_at` / `updated_at` | DateTime(tz) | no | from `TimestampMixin` |

Relationships: `profile` (1:1, `cascade="all, delete-orphan"`),
`predictions` (1:N, `cascade="all, delete-orphan"`).

### 9.3.2 `user_profiles`

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `id` | Integer PK | no | |
| `user_id` | FK → `users.id` ON DELETE CASCADE | no | **unique**, indexed |
| `phone` | String(30) | yes | |
| `city` | String(100) | yes | |
| `bio` | Text | yes | |
| `avatar_url` | String(500) | yes | |
| `preferences` | JSON | yes | free-form UI preferences |
| `created_at` / `updated_at` | DateTime(tz) | no | |

### 9.3.3 `predictions`

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `id` | Integer PK | no | |
| `user_id` | FK → `users.id` ON DELETE CASCADE | **yes** | nullable so guests can predict without being persisted |
| `city` | String(100) | no | input feature |
| `locality` | String(150) | yes | input feature |
| `property_type` | String(80) | yes | input feature |
| `area_sqft` | Float | no | input feature |
| `bedrooms` | Integer | yes | input feature |
| `bathrooms` | Integer | yes | input feature |
| `balconies` | Integer | yes | input feature |
| `age_years` | Integer | yes | input feature |
| `furnishing_status` | String(50) | yes | input feature |
| `parking` | Integer | yes | input feature |
| `predicted_price_inr` | Float | no | model output |
| `price_per_sqft_inr` | Float | yes | derived: `predicted_price_inr / area_sqft` |
| `model_name` | String(80) | no | default "Multiple Linear Regression" |
| `model_version_label` | String(40) | yes | e.g. "v5" |
| `model_version_id` | FK → `model_versions.id` ON DELETE SET NULL | yes | which artefact produced the value |
| `created_at` / `updated_at` | DateTime(tz) | no | |

Indexes: `ix_predictions_user_created (user_id, created_at)` for the
history screen, and `ix_predictions_city (city)` for city aggregation.

### 9.3.4 `datasets`

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `id` | Integer PK | no | |
| `filename` | String(255) | no | |
| `source_tag` | String(40) | no | default `SYNTHETIC` |
| `source_label` | String(255) | no | human-readable provenance string |
| `description` | Text | yes | |
| `dataset_version` | Integer | no | default 1 |
| `n_records` | Integer | no | rows after cleaning |
| `n_columns` | Integer | no | |
| `cleaning_report` | JSON | yes | full `CleaningReport` snapshot (see [13](13-data-preprocessing.md)) |
| `column_mapping` | JSON | yes | canonical → source column mapping |
| `is_active` | Boolean | no | indexed; exactly one dataset is active at a time |
| `uploaded_by_id` | FK → `users.id` ON DELETE SET NULL | yes | |
| `created_at` / `updated_at` | DateTime(tz) | no | |

Relationship: `model_versions` (1:N).

### 9.3.5 `model_versions`

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `id` | Integer PK | no | |
| `version` | Integer | no | **unique**, indexed |
| `algorithm` | String(80) | no | "Multiple Linear Regression" |
| `estimator` | String(80) | no | "LinearRegression" |
| `artifact_filename` | String(255) | no | e.g. `propintel_lr_v5.joblib` |
| `dataset_id` | FK → `datasets.id` ON DELETE SET NULL | yes | training data used |
| `is_production` | Boolean | no | indexed; true for the promoted version only |
| `n_samples` / `n_train` / `n_test` | Integer | yes | split sizes |
| `training_duration_seconds` | Float | yes | wall-clock seconds |
| `validation` | JSON | yes | promotion-gate result (see [12](12-algorithm-implementation.md)) |
| `triggered_by_id` | FK → `users.id` ON DELETE SET NULL | yes | |
| `trained_at` | DateTime(tz) | no | |
| `created_at` / `updated_at` | DateTime(tz) | no | |

Relationships: `dataset` (N:1), `metrics` (1:1, `cascade="all, delete-orphan"`),
`predictions` (1:N).

### 9.3.6 `model_metrics`

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `id` | Integer PK | no | |
| `model_version_id` | FK → `model_versions.id` ON DELETE CASCADE | no | **unique**, indexed |
| `mae` | Float | no | mean absolute error (₹) |
| `mse` | Float | no | mean squared error (₹²) |
| `rmse` | Float | no | root mean squared error (₹) |
| `r2` | Float | no | coefficient of determination |
| `cv_r2_mean` / `cv_r2_std` | Float | yes | 5-fold cross-validation |
| `cv_rmse_mean` / `cv_rmse_std` | Float | yes | |
| `comparison` | JSON | yes | array of the four compared algorithms |
| `intercept` | Float | yes | OLS intercept (₹) |
| `coefficients` | JSON | yes | per-feature coefficients |

### 9.3.7 `training_jobs`

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `id` | Integer PK | no | |
| `status` | String(20) | no | indexed; `CheckConstraint ck_training_jobs_status`: `IN ('queued','running','completed','failed')` |
| `triggered_by_id` | FK → `users.id` ON DELETE SET NULL | yes | |
| `model_version_id` | FK → `model_versions.id` ON DELETE SET NULL | yes | produced version |
| `dataset_id` | FK → `datasets.id` ON DELETE SET NULL | yes | |
| `triggered_by_label` | String(120) | yes | e.g. `admin@propintel.ai` or `cli` |
| `error_message` | Text | yes | populated on failure |
| `started_at` / `finished_at` | DateTime(tz) | yes | |
| `detail` | JSON | yes | full training result snapshot |
| `created_at` / `updated_at` | DateTime(tz) | no | |

### 9.3.8 `audit_logs`

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `id` | Integer PK | no | |
| `user_id` | FK → `users.id` ON DELETE SET NULL | yes | indexed |
| `action` | String(80) | no | indexed; e.g. `auth.login`, `model.trained` |
| `resource` | String(80) | yes | e.g. `prediction` |
| `resource_id` | String(80) | yes | |
| `detail` | JSON | yes | |
| `ip_address` | String(64) | yes | |
| `user_agent` | String(255) | yes | |
| `created_at` / `updated_at` | DateTime(tz) | no | |

Index: `ix_audit_logs_user_created (user_id, created_at)`.

## 9.4 Index summary

| Index | Table | Columns | Serves |
| --- | --- | --- | --- |
| (unique) | `users` | `email` | login lookup |
| `ix_users_role` | `users` | `role` | admin filters |
| `ix_predictions_user_created` | `predictions` | `user_id`, `created_at` | history paging |
| `ix_predictions_city` | `predictions` | `city` | city aggregation |
| `ix_datasets_is_active` | `datasets` | `is_active` | active-dataset lookup |
| (unique) | `model_versions` | `version` | registry sync |
| `ix_model_versions_is_production` | `model_versions` | `is_production` | "current model" lookup |
| `ix_training_jobs_status` | `training_jobs` | `status` | job lists |
| `ix_audit_logs_user_created` | `audit_logs` | `user_id`, `created_at` | audit screens |
| `ix_audit_logs_action` | `audit_logs` | `action` | action filtering |

## 9.5 Physical deployment of the database

* **Development / offline demonstration:** SQLite file (default
  `DATABASE_URL = sqlite:///./propintel.db`). Zero external services, so a
  reviewer can clone the repository and run the application immediately.
* **Production:** PostgreSQL — a managed instance (Supabase or Neon are the
  two documented free options in [deployment.md](deployment.md)). The
  connection string is supplied through the `DATABASE_URL` environment
  variable; no credential is ever committed.

Schema creation:

```bash
# Create/upgrade the schema
cd backend
alembic upgrade head        # uses alembic/versions/62be69bc6674_initial_schema.py
```

The application also calls `init_db()` at startup, which creates any
missing tables on a fresh SQLite file so the demonstration environment is
usable without a manual migration step.

> **No live deployment is claimed.** This document describes the schema and
> the migration mechanism that exist in the repository. It does not assert
> that a PostgreSQL instance is currently running. See
> [deployment.md](deployment.md) for the exact, unverified-by-the-author
> steps a reviewer would follow.
