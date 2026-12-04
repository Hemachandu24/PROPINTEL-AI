# 10 — Entity-Relationship Diagram

This chapter presents the PROPINTEL AI data model as an Entity-Relationship
diagram. It complements [09-database-design.md](09-database-design.md),
which lists every column and constraint, and
[08-uml-diagrams.md](08-uml-diagrams.md), which presents the same model as a
UML class diagram.

The diagram below is generated from the ORM definitions in
[models.py](../backend/app/models/models.py). All eight tables were created
by the initial Alembic revision
`backend/alembic/versions/62be69bc6674_initial_schema.py`; the diagram was
checked against the live SQLite schema at run time.

## 10.1 Entity-Relationship diagram

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : "has one"
    USERS ||--o{ PREDICTIONS  : "makes"
    USERS ||--o{ TRAINING_JOBS : "triggers"
    USERS ||--o{ AUDIT_LOGS   : "generates"
    USERS ||--o{ DATASETS     : "uploads"
    USERS ||--o{ MODEL_VERSIONS : "trains"
    DATASETS ||--o{ MODEL_VERSIONS : "trains on"
    MODEL_VERSIONS ||--|| MODEL_METRICS : "evaluated by"
    MODEL_VERSIONS ||--o{ TRAINING_JOBS : "produced by"
    MODEL_VERSIONS ||--o{ PREDICTIONS : "serves"
    DATASETS ||--o{ TRAINING_JOBS : "used in"

    USERS {
        int     id PK
        string  email UK "unique, indexed"
        string  hashed_password "Argon2id"
        string  full_name
        string  role "admin | user"
        bool    is_active
        datetime last_login_at "nullable"
        datetime created_at
        datetime updated_at
    }

    USER_PROFILES {
        int     id PK
        int     user_id FK "unique -> USERS.id"
        string  phone "nullable"
        string  city "nullable"
        text    bio "nullable"
        string  avatar_url "nullable"
        json    preferences "nullable"
        datetime created_at
        datetime updated_at
    }

    PREDICTIONS {
        int     id PK
        int     user_id FK "nullable -> USERS.id (guest predictions are not saved)"
        string  city
        string  locality "nullable"
        string  property_type "nullable"
        float   area_sqft
        int     bedrooms "nullable"
        int     bathrooms "nullable"
        int     balconies "nullable"
        int     age_years "nullable"
        string  furnishing_status "nullable"
        int     parking "nullable"
        float   predicted_price_inr
        float   price_per_sqft_inr "nullable"
        int     model_version_id FK "nullable -> MODEL_VERSIONS.id"
        string  model_name
        string  model_version_label "nullable"
        datetime created_at
        datetime updated_at
    }

    DATASETS {
        int     id PK
        string  filename
        string  source_tag "SYNTHETIC | UPLOADED"
        string  source_label
        text    description "nullable"
        int     dataset_version
        int     n_records
        int     n_columns
        json    cleaning_report "nullable"
        json    column_mapping "nullable"
        bool    is_active "indexed"
        int     uploaded_by_id FK "nullable -> USERS.id"
        datetime created_at
        datetime updated_at
    }

    MODEL_VERSIONS {
        int     id PK
        int     version UK "unique, indexed"
        string  algorithm
        string  estimator
        string  artifact_filename
        int     dataset_id FK "nullable -> DATASETS.id"
        bool    is_production "indexed"
        int     n_samples "nullable"
        int     n_train "nullable"
        int     n_test "nullable"
        float   training_duration_seconds "nullable"
        json    validation "nullable"
        int     triggered_by_id FK "nullable -> USERS.id"
        datetime trained_at
        datetime created_at
        datetime updated_at
    }

    MODEL_METRICS {
        int     id PK
        int     model_version_id FK "unique -> MODEL_VERSIONS.id"
        float   mae
        float   mse
        float   rmse
        float   r2
        float   cv_r2_mean "nullable"
        float   cv_r2_std "nullable"
        float   cv_rmse_mean "nullable"
        float   cv_rmse_std "nullable"
        json    comparison "nullable"
        float   intercept "nullable"
        json    coefficients "nullable"
    }

    TRAINING_JOBS {
        int     id PK
        string  status "queued | running | completed | failed"
        int     triggered_by_id FK "nullable -> USERS.id"
        int     model_version_id FK "nullable -> MODEL_VERSIONS.id"
        int     dataset_id FK "nullable -> DATASETS.id"
        string  triggered_by_label "nullable"
        text    error_message "nullable"
        datetime started_at "nullable"
        datetime finished_at "nullable"
        json    detail "nullable"
        datetime created_at
        datetime updated_at
    }

    AUDIT_LOGS {
        int     id PK
        int     user_id FK "nullable -> USERS.id"
        string  action "indexed"
        string  resource "nullable"
        string  resource_id "nullable"
        json    detail "nullable"
        string  ip_address "nullable"
        string  user_agent "nullable"
        datetime created_at
        datetime updated_at
    }
```

## 10.2 Cardinality notes

| Relationship | Cardinality | Delete behaviour |
| --- | --- | --- |
| `users` → `user_profiles` | 1 : 0..1 | `CASCADE` — deleting a user deletes the profile |
| `users` → `predictions` | 1 : 0..* | `CASCADE` — deleting a user deletes their saved predictions |
| `users` → `datasets` | 1 : 0..* | `SET NULL` — a dataset outlives the account that uploaded it |
| `users` → `model_versions` | 1 : 0..* | `SET NULL` |
| `users` → `training_jobs` | 1 : 0..* | `SET NULL` |
| `users` → `audit_logs` | 1 : 0..* | `SET NULL` — the audit trail must survive account deletion |
| `datasets` → `model_versions` | 1 : 0..* | `SET NULL` |
| `datasets` → `training_jobs` | 1 : 0..* | `SET NULL` |
| `model_versions` → `model_metrics` | 1 : 1 | `CASCADE` — metrics are meaningless without their version |
| `model_versions` → `training_jobs` | 1 : 0..* | `SET NULL` |
| `model_versions` → `predictions` | 1 : 0..* | `SET NULL` — a prediction keeps its cached `model_name` / `model_version_label` even if the registry row is removed |

The `CASCADE` / `SET NULL` split is deliberate:

* **Cascade** only where the child cannot exist meaningfully without the
  parent (a profile, a user's own predictions, a version's metrics).
* **Set null** everywhere the child is a historical or provenance record
  whose value outlives the parent (audit logs, dataset and model
  provenance on predictions and jobs).

## 10.3 Referential integrity and referential cycles

The schema is acyclic except for one intended pair of cross-references
between `model_versions` and `training_jobs`:

```
training_jobs.model_version_id  →  model_versions.id
model_versions.triggered_by_id  →  users.id
training_jobs.triggered_by_id   →  users.id
```

`model_versions` does **not** hold a foreign key back to `training_jobs`,
so there is no cycle. A training job points at the version it produced;
the version points at the dataset and the user that triggered it. The full
run record (metrics, cross-validation, comparison) is persisted both in the
`training_jobs.detail` JSON and in `model_metrics`, so the ML Laboratory
screen can render a version without joining the job table.

## 10.4 Selected record shapes

The following are real rows observed while verifying this design (values
read from the running application):

**A promoted model version (`model_versions` + `model_metrics`):**

| Field | Value |
| --- | --- |
| `version` | 5 |
| `algorithm` | Multiple Linear Regression |
| `artifact_filename` | `propintel_lr_v5.joblib` |
| `is_production` | true |
| `n_samples` / `n_train` / `n_test` | 5425 / 4340 / 1085 |
| `mae` | 3172886.039922496 |
| `mse` | 21182875153150.168 |
| `rmse` | 4602485.758060547 |
| `r2` | 0.8608740222172755 |
| `cv_r2_mean` | 0.8752040325213251 |
| `intercept` | 1132328.4069917854 |

**The active dataset (`datasets`):**

| Field | Value |
| --- | --- |
| `filename` | `clean_properties.csv` |
| `source_tag` | SYNTHETIC |
| `n_records` | 5425 |
| `n_columns` | 11 |
| `is_active` | true |

> **Provenance note.** The dataset referenced above is SYNTHETIC. It does
> not describe real Indian property transactions. The schema deliberately
> records `source_tag` / `source_label` on every dataset so that this
> distinction can never be lost downstream.
