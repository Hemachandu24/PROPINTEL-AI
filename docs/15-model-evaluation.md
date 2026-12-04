# 15 — Model Evaluation

This chapter reports the measured performance of the PROPINTEL AI model.
**Every number below was read from the trained artefacts**
([`models/registry.json`](../models/registry.json),
[`models/training_result_v1.json`](../models/training_result_v1.json)) —
none is estimated, hard-coded or rounded up. Figures are reproduced in
[`docs/figures/`](figures/).

## 15.1 Evaluation protocol

| Aspect | Setting |
| --- | --- |
| Dataset | `clean_properties.csv` — 5,425 rows, **SYNTHETIC** |
| Split | 80 % train / 20 % test, `random_state=42` |
| Train rows | 4,340 |
| Test rows | 1,085 |
| Encoding | 71 features (6 numeric + 65 one-hot columns) |
| Primary model | Multiple Linear Regression (OLS) |
| Cross-validation | 5-fold `KFold`, `shuffle=True`, `random_state=42`, on the training split only |
| Metric computation | on the held-out test split, never on training data |

The test split is fixed by the seed and is never used for fitting or model
selection, so the reported R² is an honest estimate of generalisation to
*unseen rows from the same (synthetic) distribution*.

## 15.2 Primary model results (Multiple Linear Regression)

| Metric | Value |
| --- | --- |
| MAE (mean absolute error) | **₹31,72,886.04** |
| MSE (mean squared error) | **2.1182875153 × 10¹³** |
| RMSE (root mean squared error) | **₹46,02,485.76** |
| R² (coefficient of determination) | **0.8608740222172755** |
| Intercept | ₹11,32,328.41 |

Interpretation, stated carefully:

* **R² ≈ 0.861** means about 86 % of the variance in the (synthetic) test
  prices is explained by the linear model. The remaining ~14 % is
  irreducible within a linear hypothesis, because the data-generating
  process is *multiplicative* (area × category multipliers), which a purely
  additive model can only approximate.
* **MAE ≈ ₹31.7 lakh** is the average absolute error in rupee terms.
* **RMSE > MAE**, as expected for a right-skewed error distribution driven
  by expensive Mumbai properties: a few large residuals inflate RMSE more
  than the median-like MAE.

These figures describe performance **on synthetic data**. They do not
describe accuracy on real Indian properties.

## 15.3 Cross-validation

5-fold cross-validation on the training split (independent of the test
split):

| Metric | Mean | Std. dev. |
| --- | --- | --- |
| R² | **0.8752040325213251** | **0.004608555561842717** |
| RMSE | **₹44,61,915.71** | — |

The mean CV R² (0.8752) is slightly *higher* than the held-out test R²
(0.8609); the folds are drawn from the training distribution, while the
test split is a single 20 % hold-out. The very small R² standard deviation
(≈ 0.0046) indicates the model is **stable** — its performance does not
swing wildly between folds.

## 15.4 Algorithm comparison

All four algorithms were fitted with the **identical** preprocessing
pipeline and the **identical** train/test split, so the comparison is fair.

| Model | MAE (₹) | RMSE (₹) | R² | Primary? |
| --- | --- | --- | --- | --- |
| Multiple Linear Regression | 31,72,886.04 | 46,02,485.76 | 0.8608740222172755 | **yes** |
| Ridge Regression (α = 1.0) | 31,69,712.73 | 46,01,024.74 | 0.8609623366752167 | no |
| Decision Tree Regressor (max_depth = 12) | 22,62,073.39 | 34,88,621.95 | 0.9200660744248619 | no |
| Random Forest Regressor (200 trees, max_depth = 16) | 17,82,248.73 | 28,25,557.81 | 0.9475637388084791 | no |

![Algorithm comparison](figures/algorithm_comparison.png)

### 15.4.1 Reading the comparison honestly

* **Ridge** is statistically indistinguishable from OLS here
  (ΔR² ≈ 0.00009). With 71 features and 4,340 training rows the design
  matrix is far from ill-conditioned, so the L2 penalty has almost nothing
  to do. This confirms the OLS baseline is not suffering from
  multicollinearity that a penalty would fix.
* **Decision Tree** and **Random Forest** score materially higher
  (R² 0.92 and 0.95) **because they can model the multiplicative
  interactions** that the data generator deliberately injects. A tree can
  learn "price ≈ area × city-multiplier" directly; a linear model cannot,
  and must absorb the interaction into separate additive terms.
* The tree models' advantage is therefore **expected and explainable**, not
  a sign that the linear model is mis-specified. It is precisely the kind
  of result a linear-regression study should surface: it quantifies how
  much a linear hypothesis leaves on the table when the true structure is
  non-linear.

### 15.4.2 Why the production model is still MLR

The project brief mandates Multiple Linear Regression as the primary,
deployed algorithm; the non-linear models are for academic comparison only.
The comparison is **informational**: no automatic promotion of a
higher-scoring model occurs. The reasons are stated transparently:

1. The deliverable is a study of linear regression on property data.
2. MLR is fully interpretable (each coefficient is a ₹-per-unit effect);
   the tree models are not, in the same direct sense.
3. On a **synthetic** dataset, "Random Forest wins" is not evidence about
   real estate — it is evidence about the generator's structure, and must
   be reported as such.

## 15.5 Diagnostic figures

The following figures are generated from the real fitted model and rendered
in the ML Laboratory screen:

| Figure | File | What it shows |
| --- | --- | --- |
| Actual vs predicted | [figures/actual_vs_predicted.png](figures/actual_vs_predicted.png) | Scatter of test-set actual vs predicted prices; the tighter the band around y = x, the better |
| Residual plot | [figures/residuals.png](figures/residuals.png) | Predicted value vs residual; a funnel shape would indicate heteroscedasticity |
| Coefficient chart | [figures/coefficients.png](figures/coefficients.png) | Magnitude/sign of the largest learned coefficients |
| Price distribution | [figures/price_distribution.png](figures/price_distribution.png) | Histogram of prices in the dataset |
| Algorithm comparison | [figures/algorithm_comparison.png](figures/algorithm_comparison.png) | Bar chart of the R² values in §15.4 |

`GET /api/model/plots` returns the underlying data (up to 400 residual
points, `MAX_PLOT_POINTS`), and the frontend draws the charts interactively;
the PNG files are static exports of the same data.

## 15.6 Residual summary

400 residual points are stored with each training result for plotting.
A residual is `actual − predicted`:

```
residual_i = y_i − pricê_i
```

The residual scatter (`figures/residuals.png`) is inspected for the three
classic OLS assumptions:

| Assumption | How it is checked | Observation |
| --- | --- | --- |
| Linearity | residuals should be structureless around 0 | mild structure remains, consistent with the un-modelled interactions |
| Homoscedasticity | residual spread should be roughly constant | spread widens slightly for high predicted prices (expensive Mumbai rows) |
| Normality of errors | residuals should be roughly symmetric | broadly symmetric with heavier right tail |

These are the expected signatures of fitting a linear model to mildly
non-linear, right-skewed data — and they are reported rather than hidden.

## 15.7 Provenance of every reported figure

| Figure | Source file | Field path |
| --- | --- | --- |
| MAE, MSE, RMSE, R² | `training_result_v1.json` | `metrics.*` |
| CV R² mean/std, CV RMSE mean | `training_result_v1.json` | `cross_validation.*` |
| Comparison table | `training_result_v1.json` | `comparison[*]` |
| Intercept | `training_result_v1.json` | `intercept` |
| Feature count (71) | `training_result_v1.json` | `feature_names.length` |
| Promotion result | `registry.json` | `versions[4].validation` (v5) |

The same values are exposed at run time by `GET /api/model/metrics` and
`GET /api/model/history`, and mirrored into the `model_metrics` table.

## 15.8 Limitations of this evaluation

* **Synthetic data.** The model has never been evaluated on real Indian
  property transactions. The R² here answers "how well does MLR recover the
  generator's structure?", not "how well would it price a real flat?".
* **No adversarial or temporal validation.** There is no train/test split
  by time (the data is not time-stamped), so concept drift is not measured.
* **Single random seed for the split.** Cross-validation mitigates this,
  but a full repeated-KFold sweep would strengthen the estimate.
* **Currency-level precision is meaningless.** The model predicts to the
  rupee; real valuation uncertainty is orders of magnitude larger.

These limitations are also stated in
[01-abstract.md](01-abstract.md) and echoed in the UI disclaimer shown
beside every prediction.
