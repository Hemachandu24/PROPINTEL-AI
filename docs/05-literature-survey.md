# 5. Literature Survey

This chapter reviews the published work that the project builds on. Every
reference listed here is a real, locatable publication; the full citation list is
in [19-references.md](19-references.md). No result is attributed to a source that
does not contain it.

## 5.1 Linear regression and the method of least squares

Multiple Linear Regression and the ordinary least squares (OLS) estimator are
classical results. **Montgomery, Peck and Vining** [1] provide the standard
engineering treatment: the model form, the normal equations, the Gauss–Markov
theorem establishing OLS as the best linear unbiased estimator under the
classical assumptions, and the diagnostic procedures (residual plots, leverage,
Cook's distance, multicollinearity via variance inflation factors) that are used
to judge whether a fitted model is trustworthy. **James, Witten, Hastie and
Tibshirani** [2] present the same material from a statistical-learning
perspective and cover categorical predictors and interaction terms, which is
directly relevant because this project one-hot-encodes four categorical
variables.

**Relevance to this project.** The model in the Machine-Learning Laboratory is
exactly the model analysed in these texts. The residual plot, the coefficient
listing and the explicit statement that coefficients describe learned
associations rather than causal effects all follow the diagnostic discipline
recommended in [1].

**Limitation.** These texts assume independent, homoscedastic errors. The
synthetic data generator in this project deliberately introduces heteroscedastic
multiplicative noise, so the classical inference assumptions are only
approximately satisfied. This is disclosed in
[15-model-evaluation.md](15-model-evaluation.md); predictive metrics such as
RMSE and R² remain valid as descriptive measures of fit even when the inferential
assumptions are not.

## 5.2 Regularisation and model comparison

**Hoerl and Kennard** [3] introduced ridge regression as a biased estimator that
trades a small amount of bias for a substantial reduction in variance when
predictors are correlated, controlled by the penalty parameter λ. The project
implements ridge as one of three academic comparison models.

**Breiman, Friedman, Olshen and Stone** [4] established classification and
regression trees; **Breiman** [5] introduced random forests, which average many
decorrelated trees and typically reduce variance relative to a single tree. Both
are included in the comparison table so that the linear model's performance can
be placed in context.

**Relevance.** The comparison in [15-model-evaluation.md](15-model-evaluation.md)
shows the tree ensembles achieving a higher R² than the linear model on the
synthetic dataset. That is consistent with the general finding in [4] and [5]
that trees capture interactions and non-linearities that additive models cannot
represent. The project reports this honestly and nonetheless keeps the linear
model in production, because interpretability and the stated project requirement
take precedence over a marginal accuracy gain on synthetic data.

## 5.3 Cross-validation and generalisation estimates

**Kohavi** [6] compared cross-validation and bootstrap for accuracy estimation and
popularised *k*-fold cross-validation as a lower-variance alternative to a single
hold-out split. **Varma and Simon** [7] demonstrated that using the same data
both to select a model and to estimate its error yields optimistic, biased
estimates — the error estimate must come from data not used for selection.

**Relevance.** The project performs five-fold cross-validation **on the training
split only**, keeping the test partition completely untouched until final
evaluation. This directly implements the recommendation of [7] and is why the CV
mean (0.8752) and the test R² (0.8609) can be compared as an overfitting check
without the CV figure being contaminated.

## 5.4 Explainability versus predictive accuracy

**Shmueli** [8] distinguishes explanatory modelling, whose goal is inference
about how predictors relate to an outcome, from predictive modelling, whose goal
is out-of-sample accuracy, and argues that the two require different validation
strategies and can legitimately be judged by different criteria.

**Relevance.** PROPINTEL AI is explicitly an explanatory-leaning system that also
reports predictive metrics. It reports coefficients (an explanatory artefact)
*and* held-out R²/RMSE (predictive artefacts), and it labels the coefficients as
measurements of association rather than of causation — the distinction Shmueli
emphasises.

## 5.5 Hedonic pricing and automated valuation in real estate

Hedonic regression — regressing property price on a vector of structural and
locational attributes — is the established econometric approach to valuing
heterogeneous goods, and is the direct antecedent of the model used here.
**Rosen** [9] formalised the hedonic model. **Pagourtzi, Assimakopoulos, Hatzichristos
and French** [10] survey the automated-valuation-model (AVM) literature and
classify the approaches used in practice, including hedonic regression,
comparable-sales adjustment, and spatial and neural methods.

**Relevance.** The feature set chosen for PROPINTEL AI — area, bedrooms,
bathrooms, balconies, age, furnishing, parking, city, locality and property type
— is a conventional hedonic specification, and the survey in [10] is the basis
for the discussion of alternative AVMs in
[18-future-enhancements.md](18-future-enhancements.md).

**Limitation.** Neither reference supplies a licence-clear Indian transaction
dataset. This is the practical obstacle that forced the project to ship a
labelled synthetic dataset; see [13-data-preprocessing.md](13-data-preprocessing.md).

## 5.6 Data preparation and outlier treatment

**Tukey** [11] introduced exploratory data analysis and the interquartile-range
fence, `Q1 − 1.5·IQR` and `Q3 + 1.5·IQR`, as a distribution-free rule for
flagging atypical observations — the rule used by this project to detect
unreasonable `area_sqft` and `price_inr` values. **Rousseeuw and Leroy** [12]
survey robust regression and outlier diagnostics and caution that automatically
discarding flagged points can remove genuine, informative observations.

**Relevance and limitation.** The project applies IQR fences, records how many
rows were removed (575) in the cleaning report shown in the Dataset Explorer, and
discloses that the fences were applied to a synthetic distribution. Following the
caution in [12], the rule is documented rather than silent, and the effect of the
removal is visible in the reported cleaning summary.

**Little and Rubin** [13] provide the standard treatment of missing-data
mechanisms (MCAR, MAR, MNAR) and of imputation, including median imputation for
continuous variables and mode imputation for categorical variables.

**Relevance.** The pipeline uses median imputation for the six numerical features
and most-frequent-value imputation for the categorical features, fitted inside
the scikit-learn `Pipeline` so that imputation statistics are learned from the
training fold only and never leak from the test partition.

## 5.7 Software frameworks

**Pedregosa et al.** [14] describe scikit-learn, whose `Pipeline` and
`ColumnTransformer` abstractions are the mechanism by which this project
guarantees that imputation, encoding and estimation are applied consistently at
training time and at prediction time. **McKinney** [15] introduced the pandas
dataframe and its `groupby`/`merge`/`to_json` machinery used throughout the
dataset service. **Harris et al.** [16] describe NumPy, the array library on
which both pandas and scikit-learn depend.

**Ramírez** [17] is the FastAPI reference; it documents the dependency-injection
system used for authentication and authorisation, the Pydantic-based request
validation, and the automatic OpenAPI/Swagger documentation. The project's
`AdminUser` and `CurrentUser` dependencies and its `/docs` Swagger UI follow this
material directly.

**Relevance.** The pinned dependency set in `backend/requirements.txt` and
`frontend/package.json` is what makes the reported metrics reproducible: an
identical environment plus the seeded generator yields an identical model.

## 5.8 Password hashing and token authentication

**Biryukov, Dinu and Khovratovich** [18] present Argon2, the memory-hard password
hashing function selected as the winner of the Password Hashing Competition, and
its variant Argon2id, which combines data-independent and data-dependent memory
access to resist both side-channel and GPU/ASIC attacks. **Jones, Bradley and
Sakimura** [19] define the JSON Web Token format used here for stateless bearer
authentication. The **OWASP Password Storage Cheat Sheet** [20] is the practical
guidance that informs the choice of Argon2id with a per-password salt and an
explicit work factor.

**Relevance.** Passwords in this project are never stored or logged in plain
text; only Argon2id hashes are persisted. Access tokens are HS256-signed JWTs
with an expiry claim, and the signing secret is read from configuration rather
than embedded in source.

## 5.9 Summary of the gap

The literature establishes (a) that hedonic linear regression is an accepted and
interpretable approach to property valuation (5.1, 5.5), (b) how such a model
should be validated (5.3), (c) that explanatory and predictive goals should be
distinguished and reported separately (5.4), (d) how to prepare imperfect
property data (5.6), and (e) the frameworks and security primitives with which to
deliver it (5.7, 5.8). What the reviewed literature does **not** supply is a
single, deployed, open application that exposes a hedonic Indian property-price
model together with its own measured evaluation, a replaceable dataset and a
retraining workflow. That integration is the contribution of this project.
