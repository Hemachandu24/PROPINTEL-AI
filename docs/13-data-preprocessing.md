# 13 — Data Preprocessing

This chapter documents where PROPINTEL AI's data comes from, how it is
generated or uploaded, how it is cleaned, and how it is transformed into
the numeric matrix the model consumes. Every number quoted here was read
from the artefacts in
[`data/processed/`](../data/processed/) — none is estimated.

The single most important statement in this document:

> **The bundled dataset is SYNTHETIC.** A licence-clear, downloadable
> Indian property-transaction dataset could not be obtained automatically
> in the build environment (Kaggle requires an authenticated account).
> The application therefore ships a fully documented, reproducible
> generator so that the entire machine-learning pipeline is genuinely
> trainable and demonstrable. The data does **not** describe real Indian
> property transactions and is never presented as if it did.

## 13.1 Data provenance and source resolution

The application's active dataset is resolved at start-up in this order
(see [dataset_service.py](../backend/app/services/dataset_service.py)):

1. If `data/processed/clean_properties.csv` exists, load it.
2. Otherwise, if a raw file exists under `data/raw/`, clean it.
3. Otherwise, **generate** the synthetic dataset, write the raw copy to
   `data/raw/synthetic_properties.csv`, clean it, and write the cleaned
   copy plus the two provenance files to `data/processed/`.

Provenance files:

| File | Purpose |
| --- | --- |
| [`dataset_info.json`](../data/processed/dataset_info.json) | Which file, seed, how many rows were generated vs kept, source tag |
| [`cleaning_report.json`](../data/processed/cleaning_report.json) | Full auditable record of every cleaning operation |

## 13.2 The synthetic data generator

Implemented in
[`backend/app/ml/synthetic_data.py`](../backend/app/ml/synthetic_data.py).
It is fully deterministic given a seed (default `seed=42`), so the whole
pipeline is reproducible.

### 13.2.1 Price generation formula

```
price_inr = area_sqft
          × base_ppsf(city)
          × locality_multiplier
          × property_type_multiplier
          × furnishing_multiplier
          × age_factor
          × (1 + 0.03 × parking)
          + 150000 × bedrooms
          + 120000 × bathrooms
          +  60000 × balconies
          + multiplicative_noise(σ = 0.10)
```

where

* `base_ppsf(city)` is a per-city, *order-of-magnitude* base price per
  square foot (Mumbai 22 000 … Jaipur 4 800). These are **not** quoted
  market rates.
* `age_factor` applies an annual depreciation of **0.006** per year.
* `PARKING_PREMIUM = 0.03` multiplies price by 3 % per parking space.
* `NOISE_SIGMA = 0.10` injects 10 % multiplicative noise.

The **multiplicative** structure is deliberate: it introduces mild
interaction between `area_sqft` and the categorical features, so the
*additive* linear model has to approximate those interactions. This yields
a realistic, non-trivial R² instead of a trivially perfect fit.

### 13.2.2 Reference dimensions

| Dimension | Values in the synthetic generator |
| --- | --- |
| Cities | 10 (Mumbai, Delhi NCR, Bengaluru, Pune, Hyderabad, Chennai, Kolkata, Ahmedabad, Coimbatore, Jaipur) |
| Localities | 47 across the ten cities, each with a deterministic multiplier (0.82 … 1.40) |
| Property types | 5 (e.g. Apartment, Villa, Independent House, Builder Floor, Studio) |
| Furnishing | 3 (Unfurnished, Semi-Furnished, Furnished) |

### 13.2.3 Deliberately injected data-quality problems

So that the cleaning stage has genuine work to do and its report is
meaningful, the generator injects:

* **Duplicates** — extra rows duplicating existing records.
* **Missing values** — blanks in `bedrooms`, `bathrooms`, `balconies`,
  `age_years` and `furnishing_status`.
* **Outliers** — a small number of unreasonable area / price values.

Observed effect on the shipped dataset (from `cleaning_report.json`):

| Metric | Value |
| --- | --- |
| Rows input to cleaning | 6,180 |
| Rows output | 5,425 |
| Duplicates removed | 180 |
| Outliers removed (IQR) | 575 |
| Rows dropped for missing required values | 0 |
| Rows dropped for invalid area | 0 |
| Rows dropped for invalid price | 0 |

`dataset_info.json` records `records_generated: 6000` and
`records_final: 5425`; the 180 duplicates bring the pre-cleaning total to
6,180.

## 13.3 Column mapping (dataset-agnostic ingestion)

Real Indian property datasets use inconsistent headers. The ingestion layer
in [`schema.py`](../backend/app/ml/schema.py) defines:

* `CANONICAL_COLUMNS` — the 11-column internal schema:
  `city, locality, property_type, area_sqft, bedrooms, bathrooms,
  balconies, age_years, furnishing_status, parking, price_inr`.
* `REQUIRED_COLUMNS` — `city`, `area_sqft`, `price_inr`. Only these must
  exist; every other feature is optional.
* `COLUMN_ALIASES` — a dictionary of known alternatives per canonical
  column (e.g. `area_sqft` ← `area`, `sqft`, `builtuparea`, `carpetarea`,
  `superbuiltuparea`, …; `bedrooms` ← `bhk`, `rooms`; `price_inr` ←
  `price`, `cost`, `amount`, …).

`resolve_column_mapping(columns, manual)` performs case- and
punctuation-insensitive detection, with a manual override that the UI
column-mapping step supplies. Detection falls back to a guarded substring
match for headers such as `Super Built up area`. `apply_column_mapping`
then renames to canonical names and guarantees every canonical column
exists (absent ones become `NaN`), so no downstream code needs conditional
branches.

For the bundled dataset the mapping is the identity mapping (all headers
already canonical) — recorded in `cleaning_report.json` → `column_mapping`.

## 13.4 The cleaning pipeline

`clean_dataframe(df, column_mapping, remove_outliers)` in
[`preprocessing.py`](../backend/app/ml/preprocessing.py) runs these steps
in order, appending every action to a `CleaningReport`:

| Step | Operation | Recording |
| --- | --- | --- |
| 1 | Resolve column mapping; raise if a required column is unmapped | `column_mapping` |
| 2 | Strip whitespace on categorical text; turn `""`/`"nan"` into `NaN` | — |
| 3 | Coerce numerics with `pd.to_numeric(errors="coerce")` | — |
| 4 | Drop exact duplicate rows | `duplicates_removed` |
| 5 | Drop rows missing `city`, `area_sqft` or `price_inr` | `rows_dropped_missing_required` |
| 6 | Drop rows with `area_sqft ≤ 0` and `price_inr ≤ 0` | `rows_dropped_invalid_area`, `rows_dropped_invalid_price` |
| 7 | Remove IQR outliers (1.5 × IQR fences on `area_sqft` and `price_inr`, intersected with documented sanity bounds) | `outliers_removed` |
| 8 | Record remaining missing values per feature (the imputer will fill them) | `missing_values_filled` |
| 9 | Record which numeric / categorical features are usable | `numeric_features_used`, `categorical_features_used` |

Documented sanity bounds (`preprocessing.py`):

| Constant | Value |
| --- | --- |
| `MIN_AREA_SQFT` / `MAX_AREA_SQFT` | 100 / 20 000 |
| `MIN_PRICE_INR` / `MAX_PRICE_INR` | 100 000 / 2 000 000 000 |

Outlier removal is only applied when more than 50 rows remain, so a small
dataset is not emptied.

## 13.5 Missing-value handling (observed)

After cleaning, the remaining blanks are left as `NaN` and handed to the
scikit-learn imputers **inside the pipeline**, guaranteeing that imputation
statistics are learned on the training fold only. The blanks that reach the
imputer in the shipped dataset are:

| Feature | Missing cells filled | Imputation strategy |
| --- | --- | --- |
| `bedrooms` | 53 | median |
| `bathrooms` | 138 | median |
| `balconies` | 644 | median |
| `age_years` | 375 | median |
| `furnishing_status` | 189 | most frequent |
| **Total** | **1,399** | — |

Numerical features → `SimpleImputer(strategy="median")`.
Categorical features → `SimpleImputer(strategy="most_frequent")`.

## 13.6 Feature transformation

The transformation step is the `ColumnTransformer` described in
[12-algorithm-implementation.md](12-algorithm-implementation.md) §12.4:

* Numeric features: median imputation → passthrough (no scaling, because
  OLS is scale-invariant and unscaled coefficients stay interpretable).
* Categorical features: most-frequent imputation →
  `OneHotEncoder(handle_unknown="ignore", sparse_output=False)`.

The result is a dense **71-column** design matrix
(6 numeric + 10 cities + 47 localities + 5 property types + 3 furnishing
values), which matches the model's `feature_names` length.

## 13.7 The cleaning summary surfaced to users

The same `CleaningReport` is:

* written to `data/processed/cleaning_report.json`,
* stored on the `datasets` row (`cleaning_report` JSON column),
* shown on the Dataset Explorer screen and returned by
  `GET /api/dataset/summary`, and
* returned by the admin `POST /api/dataset/validate` endpoint when an
  upload is checked.

This makes every cleaning decision auditable end-to-end rather than hidden
inside a notebook.

## 13.8 Uploading real data instead of the synthetic dataset

The pipeline is fully dataset-agnostic. To train on real public data:

1. Sign in as an administrator.
2. Open **Dataset Explorer → Upload**.
3. `POST /api/dataset/validate` the CSV; inspect the detected columns,
   warnings and the suggested mapping.
4. Correct the mapping if needed (`POST /api/dataset/upload` accepts a
   mapping).
5. Train from the **Machine-Learning Laboratory**
   (`POST /api/model/train`), which runs the same cleaning, split,
   fit and evaluation code.

### Ethical and licensing note

Any real dataset must be used under its own licence, must not contain
personally identifiable information, and must never be republished by this
application. The repository intentionally ships **no** real transaction
data and **no** scraped listings for that reason. When real data is
loaded, the dataset register records its own `source_tag` / `source_label`
so the UI stops showing the SYNTHETIC label for that dataset.

## 13.9 Reproducibility

| Control | Value |
| --- | --- |
| Synthetic generator seed | 42 |
| Train/test split seed | 42 |
| Cross-validation seed | 42 |
| Model `random_state` (comparison models) | 42 |
| Cleaning order | deterministic |

Given the same CSV and the same code, the cleaning report, the split and
the metrics are identical on every run. This is what allows the figures in
[15-model-evaluation.md](15-model-evaluation.md) to be quoted exactly.
