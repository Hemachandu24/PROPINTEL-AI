# 20 — Code Walkthrough

A guided, plain-language tour of two things a reader most often asks about:

1. **What does the trained formula actually look like?** (the real 71-term
   regression, with real coefficients)
2. **What happens when you click "Predict"?** (one API call traced
   end-to-end through the code)

Every number and code path below was read from the repository's own trained
artefacts and source files. No value is illustrative or invented.

Cross-references: [12-algorithm-implementation.md](12-algorithm-implementation.md)
(the method), [11-api-documentation.md](11-api-documentation.md) (the
endpoint contract), [15-model-evaluation.md](15-model-evaluation.md) (how
well it scores).

---

## Part A — The actual formula the model learned

The model is not a single equation with 11 terms. Because categorical
features are turned into yes/no switches (one-hot encoding), the deployed
formula is **one intercept plus 71 coefficients**.

### A.1 The shape

```
price = intercept
      + 6  numeric terms        (area, bedrooms, bathrooms, balconies, age, parking)
      + 10 city switches
      + 47 locality switches
      + 5  property-type switches
      + 3  furnishing switches
      = 1 + 6 + 10 + 47 + 5 + 3 = 71 terms
```

This matches the `feature_names` length of 71 in
[`models/training_result_v1.json`](../models/training_result_v1.json).

### A.2 The intercept and the six numeric terms (real values)

| Term | Coefficient (₹) | Meaning |
| --- | --- | --- |
| Intercept (β₀) | **11,32,328.41** | the base value before any feature is added |
| `+ 10,027.33 × area_sqft` | +10,027 | each additional square foot |
| `+ 97,772.26 × bedrooms` | +97,772 | each additional bedroom |
| `+ 20,970.08 × bathrooms` | +20,970 | each additional bathroom |
| `+ 1,64,845.46 × balconies` | +164,845 | each additional balcony |
| `− 99,384.64 × age_years` | −99,385 | each year of age (depreciation) |
| `+ 1,92,816.86 × parking` | +192,817 | each parking space |

So the human-readable part of the model is:

```
price = 1,132,328
      + 10,027 × area
      + 97,772 × bedrooms
      + 20,970 × bathrooms
      + 164,845 × balconies
      − 99,385 × age
      + 192,817 × parking
      + (city + locality + property_type + furnishing adjustments)
```

### A.3 The categorical adjustments (largest, real values)

Each switch is `1` when the property matches and `0` otherwise.

| Switch | Coefficient (₹) |
| --- | --- |
| `city = Mumbai` | **+1,53,95,858.63** |
| `city = Jaipur` | −55,91,887.79 |
| `city = Coimbatore` | −50,67,255.54 |
| `locality = Bandra` | +51,00,562.63 |
| `locality = Koramangala` | +51,00,515.75 |
| `locality = Andheri West` | +50,33,018.27 |
| `locality = Gurugram Sector 54` | +46,46,477.34 |

The full set of 71 coefficients lives in
[`training_result_v1.json`](../models/training_result_v1.json) and is
returned by `GET /api/model/metrics` (the ML Laboratory sorts them by
magnitude).

### A.4 A worked example

Take a property: **Bengaluru, 1,450 sq ft, 3 bedrooms, 2 bathrooms,
1 balcony, 4 years old, 1 parking** (so not Mumbai, not Bandra, etc. — those
switches are 0). The numeric part only:

```
1,132,328
+ 10,027 × 1450   = 14,539,150
+ 97,772 × 3      =    293,316
+ 20,970 × 2      =     41,940
+ 164,845 × 1     =    164,845
− 99,385 × 4      =   −397,538
+ 192,817 × 1     =    192,817
────────────────────────────────
                   16,966,858   (≈ ₹1.70 crore, before city / locality)
```

The `city = Bengaluru` and `locality = Whitefield` switches then add their
own amounts. The model's real output for this exact input was
**₹1,64,83,697.63**, so the city/locality adjustments bring it slightly below
the numeric base. The point stands: **it is all addition**, and every rupee
is traceable.

### A.5 Why some signs look surprising

`balconies` (+₹1.65 lakh) looks large, and `city = Mumbai` (+₹1.54 crore) is
very large. That is because the (synthetic) prices were generated with a
*multiplicative* rule — `area × city-rate × …` — so a purely additive model
must "compensate" by inflating the individual terms. This is exactly why the
test R² stops at 86% rather than 100%. These coefficients are **learned
associations in the synthetic data**, not market facts.

---

## Part B — One API call, traced end-to-end

Follow a single click: **Predict → `POST /api/predict`**.

### The request

```json
POST /api/predict
Authorization: Bearer <jwt>          (optional)
{
  "city": "Bengaluru", "locality": "Whitefield",
  "area_sqft": 1450, "bedrooms": 3, "bathrooms": 2,
  "parking": 1, "save": true
}
```

### Step 1 — The handler runs, and FastAPI checks who you are

The request reaches `predict()` in
[`predictions.py`](../backend/app/api/routes/predictions.py). Three
dependency "doormen" run first:

* `OptionalUser` — decodes the JWT if present, else the user is `None`
  (guests are allowed).
* `DbSession` — opens a database session.
* `payload: PredictionRequest` — Pydantic validates the body
  (`area_sqft > 0`, `city` required → otherwise **422**).

### Step 2 — The request is turned into a plain dict

```python
data = payload.model_dump(exclude={"save"})
result = model_service.predict_property(data)
```

### Step 3 — Load the trained model (the cached trip to disk)

Inside `predict_property` → `get_production_pipeline()` in
[`model_service.py`](../backend/app/services/model_service.py):

1. `registry.current_metadata()` reads `registry.json` to find the
   production version (**v5**).
2. `_load_pipeline_cached(5)` loads the file **once** and caches it in
   memory; later requests reuse it with no disk hit.
3. `registry.load_pipeline()` in
   [`registry.py`](../backend/app/ml/registry.py) performs
   `joblib.load("models/propintel_lr_v5.joblib")`.
4. If no model is registered → `ModelNotFoundError` → the route returns
   **503**.

### Step 4 — Build a one-row table that matches training exactly

`build_feature_frame()` in
[`preprocessing.py`](../backend/app/ml/preprocessing.py) builds a one-row
DataFrame with the feature columns; missing optional values become `NaN` so
the pipeline's imputers handle them the same way they did in training.

### Step 5 — Run the math

```python
predicted = float(pipeline.predict(frame)[0])
predicted = max(predicted, 0.0)          # never return a negative price
```

In one call the pipeline: median-imputes the numbers → one-hot encodes the
words → adds up the 71 terms. The price per square foot is then derived:

```python
price_per_sqft = predicted / area        # 16,483,697.63 / 1450 ≈ 11,368.07
```

### Step 6 — Decide whether to save it

```python
prediction_id = None
if current_user is not None and payload.save:      # signed in AND keep it
    row = Prediction(user_id=..., predicted_price_inr=..., model_version_id=...)
    db.add(row); db.commit(); db.refresh(row)
    prediction_id = row.id
    audit_service.record(db, action="prediction.created", ...)
```

Two deliberate safety nets:

* **Guests** (`current_user is None`) → `prediction_id` stays `null`; nothing
  is written.
* The save is wrapped in `try/except` → if the DB write fails, the route
  rolls back but **still returns the price** with `prediction_id = null`, so
  a successful valuation is never lost.

### Step 7 — The typed response goes back

```json
{
  "prediction_id": 2,
  "predicted_price_inr": 16483697.63,
  "predicted_price_formatted": "₹1,64,83,698",
  "price_per_sqft_inr": 11368.07,
  "model": { "name": "Multiple Linear Regression", "version": 5 },
  "disclaimer": "This valuation is a statistical estimate ..."
}
```

### The whole trip in one picture

```
Browser
  │  POST /api/predict { city, area, ... }
  ▼
predictions.py :: predict()          <- doormen: JWT check, DB session, Pydantic 422s
  │  payload.model_dump(exclude={save})
  ▼
model_service.predict_property()     <- the service layer
  ├─► get_production_pipeline()      <- registry.json says "v5"
  │     └─► registry.load_pipeline() <- joblib.load(models/propintel_lr_v5.joblib)  [cached]
  ├─► build_feature_frame()          <- 1-row table; blanks -> NaN
  └─► pipeline.predict()             <- impute -> one-hot -> add 71 terms
  │  price_per_sqft = price / area
  ▼
if signed-in and save:               <- persist Prediction row + audit log
  │  (guests & DB failures -> prediction_id = null, price still returned)
  ▼
PredictionResponse -> JSON -> React renders ₹1,64,83,698
```

---

## Files in this walkthrough

| Step | File |
| --- | --- |
| Route, doormen, persistence | [`predictions.py`](../backend/app/api/routes/predictions.py) |
| Service logic, currency formatting, promotion gate | [`model_service.py`](../backend/app/services/model_service.py) |
| Build the model input row | [`preprocessing.py`](../backend/app/ml/preprocessing.py) |
| Load the model file | [`registry.py`](../backend/app/ml/registry.py) |
| The real 71 coefficients | [`training_result_v1.json`](../models/training_result_v1.json) |

## The takeaway

There is **no hard-coded price anywhere**. Every number is either a learned
coefficient (read from the trained artefact) or arithmetic on the user's
input. The guest path, the signed-in path and the database-failure path are
all exercised by the end-to-end verification described in
[16-testing.md](16-testing.md).
