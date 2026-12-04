# 2. Problem Statement

## 2.1 Background

The Indian residential real-estate market is large, heterogeneous and
informationally inefficient. A typical listing advertises a total asking price
and a built-up area, leaving the buyer to compute an effective rate per square
foot and to judge, unaided, whether that rate is reasonable for the city, the
micro-market, the property type, the age of the building and the level of
furnishing.

In practice the comparison is difficult for four reasons.

1. **Micro-market effects.** Two properties a few kilometres apart in the same
   city can trade at materially different rates. Locality-level pricing differs
   substantially from the city average.
2. **Interaction between attributes.** The effect of area on price is not
   independent of location and type. A 2,000 sq ft villa in one micro-market and
   a 2,000 sq ft apartment in another are not priced by the same simple rule.
3. **Missing and inconsistent listing data.** Real listing feeds contain blank
   bedroom counts, blank furnishing status, inconsistent area units and
   duplicated entries.
4. **Opaque automated estimates.** Existing consumer-facing estimators usually
   return a single number with no explanation of which attributes drove it, how
   accurate the underlying model is on held-out data, or which algorithm
   produced it.

## 2.2 Problem Definition

There is a need for a transparent, self-contained system that can:

* accept a small, unambiguous set of property attributes and return an estimated
  price in Indian Rupees together with an estimated price per square foot;
* use a machine-learning algorithm whose internal behaviour can be inspected and
  explained to a non-technical user;
* expose the model's measured accuracy — MAE, MSE, RMSE, R² and cross-validation
  results — computed on a held-out test set, rather than an unverifiable claim;
* document the dataset it was trained on, including its provenance, its cleaning
  decisions, its duplicates and its missing-value statistics;
* let an administrator replace the dataset and retrain the model without
  modifying code;
* keep a per-user history of predictions and produce a downloadable valuation
  report;
* enforce authentication and role-based authorisation so that administrative
  operations are not reachable by ordinary users.

## 2.3 Why Multiple Linear Regression

Multiple Linear Regression is chosen as the primary algorithm for specific,
defensible reasons rather than convenience.

* **Interpretability.** Each coefficient maps to a concrete property attribute.
  A positive coefficient on `area_sqft` means price rises with area; a large
  positive coefficient on `city = Mumbai` means being in Mumbai shifts the
  estimate upward. This can be explained to a non-technical stakeholder.
* **Directional auditability.** The sign and magnitude of every coefficient can
  be reviewed for plausibility, which is impossible with a deep network.
* **Appropriateness for a continuous target.** The target, `price_inr`, is a
  continuous quantity, so a regression model — not a classifier — is the correct
  family.
* **Statistical foundation.** The method has a well-established body of theory
  covering coefficient estimation, residual analysis and the conditions under
  which inference is valid, which makes it suitable for an academic project.

## 2.4 Formal Statement

Given a labelled dataset

```
D = { (x_i, y_i) } ,  i = 1 … n
```

where `y_i = price_inr` is the price of the *i*-th property and

```
x_i = [ area_sqft, bedrooms, bathrooms, balconies,
        age_years, parking, city, locality,
        property_type, furnishing_status ]
```

the system must learn a function

```
f(x) ≈ y
```

such that:

1. `f` is obtained by least-squares estimation of the parameters of a Multiple
   Linear Regression model over an encoded feature vector `z = φ(x)`;
2. `f` is evaluated on a test partition that is never used during fitting;
3. the evaluation is reported as MAE, MSE, RMSE, R² and cross-validated R² using
   the measured values only;
4. the learned coefficients and intercept are exposed for inspection;
5. no input column that directly reveals the target is used, so no target
   leakage occurs;
6. for any new, previously unseen `x`, the system returns `f(x)` together with
   the implied price per square foot `f(x) / area_sqft`.

## 2.5 Constraints

| Constraint | Implication |
| --- | --- |
| The dataset must be legally usable and honestly labelled | If no licence-clear dataset can be obtained, ship a clearly labelled synthetic dataset and say so everywhere |
| No hard-coded metrics | All evaluation values must be computed from the trained model and stored artefacts |
| No fabricated deployment claims | Deployment is documented, not asserted, unless actually performed and verified |
| Server-side validation | All prediction inputs must be validated with Pydantic, not only in the browser |
| Password safety | Passwords must be stored only as Argon2id hashes; JWTs must never appear in frontend source |
| Reproducibility | Identical seeds and documented preprocessing must reproduce identical metrics |

## 2.6 Success Criteria

The problem is considered solved when:

1. the frontend and backend both run and are integrated;
2. the database connects and authentication works end to end;
3. a Multiple Linear Regression pipeline trains successfully and is persisted;
4. predictions are produced by loading the persisted model, not by any hard-coded
   value;
5. evaluation metrics are computed from the test partition and displayed;
6. the dashboard, dataset explorer, prediction history, comparison, PDF report
   and admin area all function;
7. the automated backend and frontend test suites pass;
8. the repository is prepared with documentation and deployment instructions.
