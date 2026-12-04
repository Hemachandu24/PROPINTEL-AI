# 3. Existing System

This chapter surveys the systems and approaches that currently address property
valuation in India, and identifies the gaps that PROPINTEL AI addresses.

## 3.1 Manual valuation by a licensed appraiser

**How it works.** A licensed valuer inspects the property, records its physical
characteristics, compares it with recent transactions in the same micro-market,
applies adjustments for age, floor, facing and amenities, and issues a signed
valuation report.

**Strengths**

* Highest accuracy for unusual or high-value properties.
* Legally admissible for mortgage and taxation purposes.
* Accounts for factors that are not present in any listing feed, such as
  construction quality and legal title.

**Weaknesses**

* Slow — typically days to weeks.
* Expensive relative to the value of a quick indicative estimate.
* Not repeatable: two valuers can arrive at different figures.
* Impossible to apply at the scale of an entire city for exploratory analysis.

## 3.2 The circle rate / ready-reckoner route

**How it works.** State governments publish minimum valuation rates per square
foot for registration purposes, banded by locality and sometimes by property
type.

**Strengths**

* Authoritative, published and free.
* Legally authoritative for stamp duty.

**Weaknesses**

* These are statutory *minimum* rates, not market prices, and are revised
  infrequently. Actual transactions commonly occur well above them.
* No response to property-specific attributes such as age or furnishing.
* Not a price *prediction* tool in any meaningful sense.

## 3.3 Portal "price trends" pages

**How it works.** Large listing portals publish aggregate charts of average
asking price per square foot by city and locality.

**Strengths**

* Free, updated frequently, and widely used.
* Useful for a coarse sanity check.

**Weaknesses**

* Descriptive, not predictive: they report averages of *asking* prices, not
  estimates for a specific property.
* Asking prices are systematically above transaction prices.
* Locality-level averages conceal wide within-locality dispersion.
* No model, no accuracy measurement and no explanation of drivers.

## 3.4 Consumer-facing instant estimate widgets

**How it works.** Some portals offer an "instant estimate" for a specific
address or configuration.

**Strengths**

* Fast and convenient.
* Uses a large proprietary transaction and listing corpus.

**Weaknesses**

* Closed source: the algorithm is undisclosed and the model cannot be inspected.
* Accuracy is not published as a verifiable held-out metric.
* Coverage is limited to addresses the operator has data for.
* Estimates are not reproducible or auditable by a third party.

## 3.5 Academic regression studies on Indian housing data

**How it works.** Peer-reviewed and student studies fit hedonic price models —
typically ordinary least squares — to housing datasets for one city, and report
coefficients and goodness of fit.

**Strengths**

* Methodologically transparent; the model is fully specified.
* Establishes that hedonic regression is an accepted approach for this domain.

**Weaknesses**

* Usually a one-off analysis in a notebook; not delivered as a usable
  application.
* Single-city scope with no dataset-management or retraining path.
* No user accounts, history, reporting or administrative controls.
* Results frequently not reproducible because the notebook, data revision and
  library versions are not pinned.

## 3.6 Gap analysis

| Capability | Licensed valuer | Circle rate | Portal trends | Instant estimate | Academic study | **PROPINTEL AI** |
| --- | --- | --- | --- | --- | --- | --- |
| Property-specific estimate | Yes | No | No | Yes | Yes | **Yes** |
| Algorithm disclosed | n/a | n/a | No | No | Yes | **Yes** |
| Held-out accuracy published | n/a | n/a | No | No | Sometimes | **Yes** |
| Coefficients inspectable | Manual | No | No | No | Yes | **Yes** |
| Reproducible | No | Yes | No | No | Rarely | **Yes** |
| Deployed as an application | n/a | Yes | Yes | Yes | No | **Yes** |
| User accounts and history | n/a | No | Partial | Partial | No | **Yes** |
| Dataset replaceable / retrainable | n/a | n/a | No | No | No | **Yes** |
| Administrative controls | n/a | n/a | No | No | No | **Yes** |
| Comparable properties side by side | Manual | No | Partial | No | No | **Yes** |
| Exportable valuation report | Yes | No | No | No | No | **Yes** |

## 3.7 Specific limitations the project targets

1. **Opacity.** No widely available Indian estimator publishes a verifiable
   held-out R² for its own model. PROPINTEL AI publishes MAE, MSE, RMSE, R² and
   cross-validated R² computed on a held-out test partition, and displays them in
   the product.
2. **Single-property focus.** Existing tools answer "what is this worth?" but not
   "how do these three options compare?". PROPINTEL AI supports a three-way
   comparison driven by the same prediction engine.
3. **Static datasets.** Existing tools offer no path for a user to supply their
   own dataset. PROPINTEL AI provides a CSV upload flow with column mapping,
   validation, a cleaning report and one-click retraining.
4. **No auditability.** Existing tools keep no per-user record. PROPINTEL AI
   stores every prediction for the owning user, produces a PDF report per
   prediction, and records administrative actions in an audit log.
5. **No explanation.** Existing tools return a number. PROPINTEL AI returns the
   number *and* the coefficients, the intercept, the residual distribution and
   the feature directions that produced it.

## 3.8 Honest note on the existing-system comparison

The columns for licensed valuers and circle rates describe institutional
practice, not software features, and the comparison is therefore indicative
rather than like-for-like. No claim is made that PROPINTEL AI produces
estimates as accurate as a licensed valuer; on the contrary, the application
itself displays a valuation disclaimer stating that its output is an academic
statistical estimate.
