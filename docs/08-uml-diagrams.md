# 8. UML Diagrams

The diagrams in this chapter are written in Mermaid syntax, which renders
directly on GitHub and in most modern Markdown viewers. Each diagram reflects the
code as implemented; no diagram describes a capability the system does not have.

## 8.1 UML class diagram — domain entities

```mermaid
classDiagram
    class User {
        +int id
        +str email
        +str hashed_password
        +str full_name
        +str role
        +bool is_active
        +datetime last_login_at
        +datetime created_at
        +datetime updated_at
        +is_admin() bool
    }

    class UserProfile {
        +int id
        +int user_id
        +str phone
        +str city
        +str bio
        +str avatar_url
        +dict preferences
        +datetime created_at
        +datetime updated_at
    }

    class Prediction {
        +int id
        +int user_id
        +str city
        +str locality
        +str property_type
        +float area_sqft
        +int bedrooms
        +int bathrooms
        +int balconies
        +int age_years
        +str furnishing_status
        +int parking
        +float predicted_price_inr
        +float price_per_sqft_inr
        +int model_version_id
        +str model_name
        +str model_version_label
        +datetime created_at
    }

    class Dataset {
        +int id
        +str filename
        +str source_tag
        +str source_label
        +str description
        +int dataset_version
        +int n_records
        +int n_columns
        +dict cleaning_report
        +dict column_mapping
        +bool is_active
        +int uploaded_by_id
        +datetime created_at
    }

    class ModelVersion {
        +int id
        +int version
        +str algorithm
        +str estimator
        +str artifact_filename
        +int dataset_id
        +bool is_production
        +int n_samples
        +int n_train
        +int n_test
        +float training_duration_seconds
        +dict validation
        +int triggered_by_id
        +datetime trained_at
    }

    class ModelMetric {
        +int id
        +int model_version_id
        +float mae
        +float mse
        +float rmse
        +float r2
        +float cv_r2_mean
        +float cv_r2_std
        +float cv_rmse_mean
        +float cv_rmse_std
        +list comparison
        +float intercept
        +list coefficients
    }

    class TrainingJob {
        +int id
        +str status
        +int triggered_by_id
        +int model_version_id
        +int dataset_id
        +str triggered_by_label
        +str error_message
        +datetime started_at
        +datetime finished_at
        +dict detail
    }

    class AuditLog {
        +int id
        +int user_id
        +str action
        +str resource
        +str resource_id
        +dict detail
        +str ip_address
        +str user_agent
        +datetime created_at
    }

    User "1" --> "0..1" UserProfile : has
    User "1" --> "0..*" Prediction : owns
    User "1" --> "0..*" AuditLog : generates
    User "1" --> "0..*" Dataset : uploaded
    User "1" --> "0..*" ModelVersion : triggered
    Dataset "1" --> "0..*" ModelVersion : trains
    ModelVersion "1" --> "1" ModelMetric : evaluated by
    ModelVersion "1" --> "0..*" Prediction : produced
    ModelVersion "1" --> "0..*" TrainingJob : results from
    Dataset "1" --> "0..*" TrainingJob : used by
```

## 8.2 UML class diagram — service layer

```mermaid
classDiagram
    class ModelService {
        +registry
        +predict_property(features) dict
        +compare_properties(items) dict
        +model_info() dict
        +model_metrics() dict
        +model_history() list
        +run_training(triggered_by, promote, run_comparison) dict
        +validate_candidate(metrics) dict
        +format_inr(value) str
    }

    class DatasetService {
        +ensure_dataset(generate_if_missing) DatasetBundle
        +build_synthetic_dataset(n_rows, seed) DatasetBundle
        +load_uploaded_file(content, filename, mapping) DatasetBundle
        +validate_upload(content, filename, mapping) dict
        +activate_uploaded_dataset(content, filename, mapping) DatasetBundle
        +dataset_summary(bundle) dict
        +filter_options(bundle) dict
        +dataset_rows(bundle, page, page_size, ...) dict
    }

    class ReportService {
        +build_prediction_report(prediction, user) bytes
    }

    class AuditService {
        +record(db, action, user, resource, resource_id, detail, ip, ua) AuditLog
    }

    class RegistrySync {
        +sync_dataset(db) Dataset
        +sync_model_versions(db, dataset_row) list
    }

    class MlRegistry {
        +load_current() Pipeline
        +current_metadata() dict
        +model_is_available() bool
        +register_version(result) dict
        +promote(version) dict
    }

    class Preprocessing {
        +build_pipeline(numeric, categorical) Pipeline
        +clean_dataframe(df, column_mapping) tuple
    }

    ModelService --> MlRegistry
    ModelService --> Preprocessing
    DatasetService --> Preprocessing
    DatasetService --> MlRegistry
    RegistrySync --> MlRegistry
    ReportService --> MlRegistry
```

## 8.3 UML component diagram

```mermaid
graph TB
    subgraph Frontend["«component» PROPINTEL AI Frontend"]
        P1["«component» Landing Page"]
        P2["«component» Auth Pages"]
        P3["«component» Dashboard"]
        P4["«component» Prediction Module"]
        P5["«component» Comparison Module"]
        P6["«component» Explorer Module"]
        P7["«component» Dataset Explorer"]
        P8["«component» ML Laboratory"]
        P9["«component» History Module"]
        P10["«component» Admin Console"]
        SH["«component» UI Kit<br/>button · card · input · table<br/>tabs · badge · skeleton · stat-card"]
        CH["«component» Chart Kit<br/>Recharts wrappers"]
        CT["«component» Contexts<br/>AuthContext · ThemeContext"]
    end

    subgraph Backend["«component» PROPINTEL AI Backend"]
        B1["«component» Auth Router"]
        B2["«component» Prediction Router"]
        B3["«component» Dataset Router"]
        B4["«component» Model Router"]
        B5["«component» Analytics Router"]
        B6["«component» Report Router"]
        B7["«component» Admin Router"]
        B8["«component» Health Router"]
        SEC["«component» Security<br/>Argon2id · JWT"]
    end

    subgraph Infra["«component» Infrastructure"]
        DBM["«component» Database"]
        MR["«component» Model Registry"]
        FS["«component» Artefact Store"]
    end

    P1 --> B8
    P2 --> B1
    P3 --> B5
    P4 --> B2
    P5 --> B2
    P6 --> B3
    P7 --> B3
    P8 --> B4
    P9 --> B2
    P10 --> B7
    P4 --> CH
    P3 --> CH
    P8 --> CH
    P6 --> CH
    P10 --> SH
    CT --> P2
    B1 --> SEC
    B2 --> MR
    B4 --> MR
    B3 --> MR
    MR --> FS
    B1 --> DBM
    B2 --> DBM
    B3 --> DBM
    B4 --> DBM
    B7 --> DBM
```

## 8.4 UML package diagram

```mermaid
graph TD
    ROOT["propintel-ai"]
    ROOT --> FE["frontend/"]
    ROOT --> BE["backend/"]
    ROOT --> ML["ml/"]
    ROOT --> DATA["data/"]
    ROOT --> MODELS["models/"]
    ROOT --> DOCS["docs/"]
    ROOT --> SHOTS["screenshots/"]

    FE --> FESRC["src/"]
    FESRC --> FEC["components/<br/>ui · layout · charts · prediction · common"]
    FESRC --> FEP["pages/"]
    FESRC --> FEL["layouts (in components/layout)"]
    FESRC --> FEH["hooks/"]
    FESRC --> FES["services/"]
    FESRC --> FECTX["contexts/"]
    FESRC --> FET["types/"]
    FESRC --> FEU["utils/ (lib/)"]

    BE --> BEAPP["app/"]
    BEAPP --> BEAPI["api/<br/>routes · deps · serializers"]
    BEAPP --> BECORE["core/<br/>config · security · logging"]
    BEAPP --> BEMOD["models/"]
    BEAPP --> BESCH["schemas/"]
    BEAPP --> BESVC["services/"]
    BEAPP --> BEML["ml/<br/>preprocessing · train · registry · schema · synthetic_data"]
    BEAPP --> BEDB["database/"]
    BE --> BEMAIN["main.py"]
    BE --> BETESTS["tests/"]
    BE --> BEALEMBIC["alembic/"]

    ML --> MLT["train.py"]
    ML --> MLE["evaluate.py"]
    ML --> MLN["notebooks/"]

    DATA --> DR["raw/"]
    DATA --> DP["processed/"]
    MODELS --> MART["propintel_lr_vN.joblib"]
    MODELS --> MREG["registry.json"]
    MODELS --> MRES["training_result_vN.json"]
```

## 8.5 UML state diagram — training job

```mermaid
stateDiagram-v2
    [*] --> queued : TrainingJob row created
    queued --> running : run_training() begins
    running --> completed : metrics computed, artefact written
    running --> failed : exception during preprocessing or fitting
    completed --> promoted : validation gate passed
    completed --> not_promoted : gate blocked (R² too low or regression)
    promoted --> [*]
    not_promoted --> [*]
    failed --> [*]
```

## 8.6 UML state diagram — prediction lifecycle

```mermaid
stateDiagram-v2
    [*] --> Submitted : user submits the form
    Submitted --> Validating : client-side (Zod) passes
    Validating --> Rejected : server-side (Pydantic) fails → 422
    Validating --> Inferring : request accepted
    Inferring --> Unavailable : no trained model → 503
    Inferring --> Persisting : pipeline.predict() succeeded
    Persisting --> Saved : authenticated and save=true
    Persisting --> Unsaved : guest, or save=false
    Saved --> Reported : user downloads the PDF report
    Saved --> Deleted : user deletes the record
    Unsaved --> [*]
    Reported --> [*]
    Deleted --> [*]
    Rejected --> [*]
    Unavailable --> [*]
```

## 8.7 UML object diagram — a predicted valuation

```mermaid
graph LR
    O1["p : Prediction<br/>prediction_id = 2<br/>city = Bengaluru<br/>locality = Whitefield<br/>area_sqft = 1450.0<br/>bedrooms = 3<br/>bathrooms = 2<br/>balconies = 1<br/>age_years = 4<br/>furnishing_status = Semi-Furnished<br/>parking = 1<br/>predicted_price_inr = 16483697.63<br/>price_per_sqft_inr = 11368.07"]
    O2["m : ModelSummary<br/>name = Multiple Linear Regression<br/>estimator = LinearRegression<br/>version = 1<br/>r2 = 0.8608740222172755<br/>rmse = 4602485.758060547<br/>mae = 3172886.039922496"]
    O1 --> O2 : produced by
```

## 8.8 Notation note

These diagrams use UML 2.x conventions adapted to Mermaid:

* `«component»` marks a component;
* multiplicity on an association is written `"min..max"`;
* the class diagrams show attributes and operations, not full visibility
  modifiers for every ORM column, in the interest of legibility;
* the sequence diagram's `autonumber` yields the message ordering.
