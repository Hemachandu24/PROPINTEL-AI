# 14 — Data Dictionary

This chapter defines every field the application understands: the canonical
dataset schema consumed by the ML pipeline, the derived fields the
application computes, and the columns the API exposes. It is the reference
for anyone mapping a new dataset, reading an API response, or interpreting
a database row.

The canonical schema is declared once in
[`backend/app/ml/schema.py`](../backend/app/ml/schema.py)
(`CANONICAL_COLUMNS`); the storage equivalents are in
[`backend/app/models/models.py`](../backend/app/models/models.py).

## 14.1 Canonical dataset schema (11 columns)

| # | Column | Data type | Required | Unit | Description | Allowed / expected values |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `city` | string (categorical) | **yes** | — | Metro / city in which the property is located | One of the cities present in the dataset. Synthetic set: Mumbai, Delhi NCR, Bengaluru, Pune, Hyderabad, Chennai, Kolkata, Ahmedabad, Coimbatore, Jaipur |
| 2 | `locality` | string (categorical) | no | — | Neighbourhood / micro-market within the city | Free text; synthetic set uses 47 known localities |
| 3 | `property_type` | string (categorical) | no | — | Structural type of the property | Synthetic set: Apartment, Villa, Independent House, Builder Floor, Studio |
| 4 | `area_sqft` | float (numeric) | **yes** | square feet | Built-up / carpet area used for pricing | `> 0`; sanity-bounded to 100 – 20 000 |
| 5 | `bedrooms` | integer (numeric) | no | count | Number of bedrooms (BHK) | `≥ 0`; median-imputed |
| 6 | `bathrooms` | integer (numeric) | no | count | Number of bathrooms | `≥ 0`; median-imputed |
| 7 | `balconies` | integer (numeric) | no | count | Number of balconies | `≥ 0`; median-imputed |
| 8 | `age_years` | integer (numeric) | no | years | Age of the property | `≥ 0`; median-imputed |
| 9 | `furnishing_status` | string (categorical) | no | — | Furnishing level | Unfurnished, Semi-Furnished, Furnished; most-frequent-imputed |
| 10 | `parking` | integer (numeric) | no | count | Number of covered / dedicated parking spaces | `≥ 0`; median-imputed |
| 11 | `price_inr` | float (numeric) | **yes** | INR | **Target** — sale price of the property | `> 0`; sanity-bounded to 100 000 – 2 000 000 000 |

`REQUIRED_COLUMNS = [city, area_sqft, price_inr]`. All other columns are
optional; the encoder width shrinks automatically when one is absent.

`TARGET_COLUMN = price_inr`.

### 14.1.1 Which columns are model inputs

| Role | Columns |
| --- | --- |
| Numeric features | `area_sqft`, `bedrooms`, `bathrooms`, `balconies`, `age_years`, `parking` |
| Categorical features (one-hot) | `city`, `locality`, `property_type`, `furnishing_status` |
| Target | `price_inr` |

## 14.2 Accepted input column aliases

The ingestion layer recognises these alternative headers
(`COLUMN_ALIASES` in
[`schema.py`](../backend/app/ml/schema.py)). Detection is case- and
punctuation-insensitive.

| Canonical | Aliases |
| --- | --- |
| `city` | `cityname`, `locationcity`, `metro`, `region`, `location` |
| `locality` | `localityname`, `neighbourhood`, `neighborhood`, `suburb`, `society`, `project`, `address` |
| `property_type` | `propertytype`, `type`, `propertystyle`, `hometype`, `category`, `apartmenttype`, `buildingtype` |
| `area_sqft` | `area`, `sqft`, `squarefeet`, `builtuparea`, `carpetarea`, `superbuiltuparea`, `totalarea`, `sizeinsqft`, `areainsqft`, `bhkarea` |
| `bedrooms` | `bedroom`, `bhk`, `bhkcount`, `noofbedrooms`, `rooms` |
| `bathrooms` | `bathroom`, `bath`, `baths`, `noofbathrooms`, `toilets` |
| `balconies` | `balcony`, `balconycount`, `noofbalconies` |
| `age_years` | `age`, `propertyage`, `ageofproperty`, `yearsold`, `buildingage`, `ageinyears` |
| `furnishing_status` | `furnishing`, `furnished`, `furnish`, `furnishstatus` |
| `parking` | `parkingspace`, `carparking`, `parkings`, `parkingavailable`, `noofparking`, `parkingcount` |
| `price_inr` | `price`, `cost`, `saleprice`, `amount`, `priceinrs`, `priceinrupees`, `totalprice`, `value`, `target` |

## 14.3 Derived / computed fields

These are produced by the application, not supplied by the user.

| Field | Definition | Where used |
| --- | --- | --- |
| `predicted_price_inr` | `pipeline.predict(features)` | prediction response, `predictions` table |
| `price_per_sqft_inr` | `predicted_price_inr / area_sqft` | prediction response, PDF report |
| `predicted_price_formatted` | Indian lakh/crore grouping, e.g. `₹1,64,83,698` | responses, UI |
| `predicted_price_crore` | `predicted_price_inr / 1e7`, to 2 decimals | UI summary cards |

The Indian numbering system is implemented once in the formatting helpers
(`model_service.format_inr`) so every screen, PDF and API response agrees.

## 14.4 Dataset statistics exposed by the API

`GET /api/dataset/summary` returns the following shape (values are the
real figures for the shipped synthetic dataset):

| Field | Meaning | Observed value |
| --- | --- | --- |
| `filename` | Active dataset file | `clean_properties.csv` |
| `source_tag` | Provenance tag | `SYNTHETIC` |
| `source_label` | Human-readable provenance | `SYNTHETIC (generated, not real market data)` |
| `n_records` | Rows after cleaning | 5,425 |
| `n_columns` | Columns | 11 |
| `duplicates` | Duplicate rows remaining | 0 |
| `missing_cells` | Total missing cells | 1,399 |
| `cities` | Distinct cities | 10 |
| `localities` | Distinct localities | 47 |
| `property_types` | Distinct property types | 5 |
| `furnishing_values` | Distinct furnishing values | 3 |
| `average_price_inr` | Mean price across the dataset | ₹1,72,77,921 (approx., computed live) |

`GET /api/dataset/options` returns the enumerations actually present:
`cities`, `localities_by_city`, `property_types`, `furnishing_status`,
`source_label`.

## 14.5 Database field reference

The full column list, types, nullability, constraints and indexes for the
eight tables are given in
[09-database-design.md](09-database-design.md) §9.3. The mapping between
the canonical dataset columns and the persisted `predictions` columns is
one-to-one (all eleven input columns are echoed onto the prediction row),
plus the four result / provenance columns
(`predicted_price_inr`, `price_per_sqft_inr`, `model_name`,
`model_version_label`) and the `model_version_id` foreign key.

## 14.6 Data types and portability

| Layer | Numeric | Categorical | Timestamp | JSON |
| --- | --- | --- | --- | --- |
| CSV dataset | float / int | string | — | — |
| pandas | float64 / int64 | object / string | datetime64 | — |
| ORM (SQLAlchemy) | `Float` / `Integer` | `String(n)` | `DateTime(timezone=True)` | `JSON` |
| SQLite | REAL / INTEGER | TEXT | TEXT | TEXT |
| PostgreSQL | double precision / integer | varchar(n) | timestamptz | jsonb / json |

All types are chosen to behave identically on SQLite and PostgreSQL, which
is what allows the identical schema (and the identical application code) to
run in development and in production.

## 14.7 Provenance metadata

| Field | Location | Meaning |
| --- | --- | --- |
| `source_tag` | `dataset_info.json`, `datasets` table | `SYNTHETIC` or the uploaded dataset's own tag |
| `source_label` | same | Display string that must be shown wherever the data is used |
| `seed` | `dataset_info.json` | Generation seed (42) |
| `records_generated` | `dataset_info.json` | Rows the generator produced (6000) |
| `records_final` | `dataset_info.json` | Rows that survived cleaning (5425) |
| `version` | `dataset_info.json` | Dataset version (1) |
| `column_mapping` | `cleaning_report.json`, `datasets` table | canonical → source header |
| `detected_source_tags` | `cleaning_report.json` | Any `data_source` tags found in the uploaded file |

> **Reminder.** The bundled dataset is SYNTHETIC. Nothing in this data
> dictionary should be read as a description of real Indian property
> transactions.
