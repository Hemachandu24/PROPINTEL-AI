# 17 — User Interface

The PROPINTEL AI frontend is a single-page application (SPA) built with
**React 18 + TypeScript + Vite**, styled with **Tailwind CSS**, routed by
**react-router-dom**, with **lucide-react** icons and **Recharts** for
charts. It talks to the FastAPI backend over JSON; in development Vite
proxies `/api` to the backend.

This chapter describes the screen inventory, the navigation model, the
design language and the responsive behaviour. Static captures are collected
in [`screenshots/`](../screenshots/).

## 17.1 Route map

Routes are declared in [`App.tsx`](../frontend/src/App.tsx):

| Route | Page | Access | Purpose |
| --- | --- | --- | --- |
| `/` | [Landing](../frontend/src/pages/Landing.tsx) | public | Marketing / explainer page with the value proposition and entry points |
| `/login` | [Login](../frontend/src/pages/Login.tsx) | public | Sign in |
| `/register` | [Register](../frontend/src/pages/Register.tsx) | public | Create an account |
| `/forgot-password` | [ForgotPassword](../frontend/src/pages/ForgotPassword.tsx) | public | Request / complete a password reset |
| `/app` | [Dashboard](../frontend/src/pages/Dashboard.tsx) | **user** | KPI overview: dataset, model, prediction stats |
| `/app/predict` | [Predict](../frontend/src/pages/Predict.tsx) | **user** | Single-property valuation |
| `/app/compare` | [Compare](../frontend/src/pages/Compare.tsx) | **user** | Side-by-side comparison of 2–3 properties |
| `/app/explorer` | [Explorer](../frontend/src/pages/Explorer.tsx) | **user** | Market explorer: city / locality analytics |
| `/app/dataset` | [DatasetExplorer](../frontend/src/pages/DatasetExplorer.tsx) | **user** | Browse the dataset; upload CSV (admin) |
| `/app/ml-lab` | [MLLab](../frontend/src/pages/MLLab.tsx) | **user** | Model metrics, charts, coefficients, retrain (admin) |
| `/app/history` | [History](../frontend/src/pages/History.tsx) | **user** | Paginated prediction history; download PDFs |
| `/app/profile` | [Profile](../frontend/src/pages/Profile.tsx) | **user** | Profile and password management |
| `/app/admin` | [AdminDashboard](../frontend/src/pages/AdminDashboard.tsx) | **admin** | Users, system overview, audit log |
| `*` | [NotFound](../frontend/src/pages/NotFound.tsx) | public | 404 |

Route protection is implemented by
[`ProtectedRoute` / `AdminRoute`](../frontend/src/components/layout/ProtectedRoute.tsx):

* `ProtectedRoute` redirects unauthenticated visitors to `/login`.
* `AdminRoute` additionally requires `role === "admin"`; a standard user is
  redirected away from `/app/admin`.

## 17.2 Navigation model

Authenticated pages share [`DashboardLayout`](../frontend/src/components/layout/DashboardLayout.tsx):
a persistent left sidebar (desktop), a collapsible drawer (mobile), a top
bar with the theme toggle and account menu, and a scrollable content area.

Sidebar items (from
[`SidebarNav.tsx`](../frontend/src/components/layout/SidebarNav.tsx)), in
order:

1. Dashboard
2. Predict Price
3. Compare
4. Market Explorer
5. Dataset Explorer
6. ML Laboratory
7. Prediction History
8. Profile
9. Admin *(rendered only when `isAdmin`)*

A persistent sidebar footer card states that **Multiple Linear Regression**
is the primary prediction model and that metrics are computed on a held-out
test split — a small but deliberate transparency cue.

## 17.3 Screen-by-screen description

### 17.3.1 Landing

Brand, a one-line problem/solution statement, the three headline
capabilities (predict, explore, analyse), and calls to action that route to
`/register` and `/login`. It also carries the SYNTHETIC-data disclosure so
a first-time visitor sees the provenance before signing in.

### 17.3.2 Dashboard

KPI cards (`StatCard`) driven by `GET /api/analytics/overview`:
total predictions, the user's own predictions, total users (admin), the
active model version and its R², and the dataset size. A "recent activity"
list shows the last few predictions with their formatted prices.

### 17.3.3 Predict Price

The core screen. [`PropertyForm`](../frontend/src/components/prediction/PropertyForm.tsx)
collects city, locality (dependent on city), property type, area, bedrooms,
bathrooms, balconies, age, furnishing and parking, with client-side
validation that mirrors the server's rules (`area_sqft > 0`, `city`
required). On submit it calls `POST /api/predict`;
[`PredictionResult`](../frontend/src/components/prediction/PredictionResult.tsx)
renders the price in Indian formatting, the price per square foot, the model
version used, and the
[`DisclaimerNote`](../frontend/src/components/common/DisclaimerNote.tsx).

### 17.3.4 Compare

Lets the user define two or three properties and calls `POST /api/compare`.
Results are shown as a table plus a Recharts bar chart, highlighting the
cheapest and most expensive options and the spread.

### 17.3.5 Market Explorer

City- and locality-level analytics from `GET /api/analytics/cities` and
`GET /api/analytics/price-distribution`: average price per city, a price
histogram, and a property-type breakdown. All values are computed live from
the dataset.

### 17.3.6 Dataset Explorer

A paginated, filterable table of dataset rows
(`GET /api/dataset`) with search, city / property-type / locality filters
and price-range controls. A statistics header shows the missing-cell and
duplicate counts from the cleaning report. Administrators additionally see
an **Upload** panel that validates (`POST /api/dataset/validate`) and
activates (`POST /api/dataset/upload`) a CSV.

### 17.3.7 ML Laboratory

The academic centrepiece. It shows:

* the production model's identity and version (`GET /api/model/info`),
* MAE / RMSE / R² / cross-validation values (`GET /api/model/metrics`),
* actual-vs-predicted and residual charts (`GET /api/model/plots`),
* the largest coefficients, sorted by magnitude,
* the version history table (`GET /api/model/history`),
* for administrators, a **Retrain** control (`POST /api/model/train`) that
  reports the promotion-gate outcome.

### 17.3.8 Prediction History

A paginated list of the user's saved predictions
(`GET /api/predictions`) with city, area, price, date, and actions to view,
download the PDF (`GET /api/reports/prediction/{id}`) or delete
(`DELETE /api/predictions/{id}`).

### 17.3.9 Profile

Edit the display name and profile fields, and change the password
(`POST /api/auth/change-password`).

### 17.3.10 Admin Dashboard

Admin-only. Users table with role/active controls
(`GET`/`PATCH /api/admin/users`), a system overview
(`GET /api/admin/overview`), and the audit log with action filtering
(`GET /api/admin/audit-logs`, `GET /api/admin/audit-actions`). The
self-deactivation / self-demotion guards are surfaced as disabled controls
with an explanatory tooltip.

## 17.4 Design language

| Aspect | Choice |
| --- | --- |
| Component library | Custom primitives in [`components/ui/`](../frontend/src/components/ui/) — `button`, `card`, `input`, `table`, `tabs`, `badge`, `stat-card`, `skeleton`, `empty-state` |
| Colour system | Tailwind theme tokens (`primary`, `muted`, `border`, `foreground`) with a **light / dark** toggle |
| Typography | A single sans-serif stack; tabular figures for prices |
| Currency | Indian grouping (`₹1,64,83,698`) via [`lib/format.ts`](../frontend/src/lib/format.ts) |
| Icons | `lucide-react`, consistent 18 px stroke weight |
| Feedback | `skeleton` loaders while fetching; `empty-state` when a list is empty; inline error text on failure |
| Accessibility | Semantic elements, labelled inputs, keyboard-navigable nav links, visible focus states |

## 17.5 State management and data fetching

* **Auth** — [`AuthContext`](../frontend/src/contexts/AuthContext.tsx)
  holds the current user and JWT; it exposes `isAdmin` used by the sidebar
  and `AdminRoute`.
* **Theme** — [`ThemeContext`](../frontend/src/contexts/ThemeContext.tsx)
  persists the light/dark preference.
* **Data fetching** — the reusable
  [`useFetch`](../frontend/src/hooks/useFetch.ts) hook wraps calls in
  loading/error/data state; [`useDebounced`](../frontend/src/hooks/useDebounced.ts)
  debounces the search inputs. The API client is centralised in
  [`lib/api.ts`](../frontend/src/lib/api.ts) and
  [`services/api.ts`](../frontend/src/services/api.ts), which attach the
  bearer token and normalise errors.

## 17.6 Responsive behaviour

* **Desktop (≥ 1024 px):** fixed sidebar, multi-column card grids, full data
  tables.
* **Tablet (768–1023 px):** sidebar collapses to a drawer; grids reduce to
  two columns.
* **Mobile (< 768 px):** single-column layout; tables become horizontally
  scrollable; forms stack vertically; the primary action remains reachable
  without scrolling.

## 17.7 Screenshots

Capture these screens into [`screenshots/`](../screenshots/) for the final
report (the directory exists and is part of the mandated repository tree):

| File name | Screen |
| --- | --- |
| `01-landing.png` | Landing page |
| `02-login.png` | Login |
| `03-register.png` | Registration |
| `04-dashboard.png` | Dashboard |
| `05-predict-form.png` | Predict — form |
| `06-predict-result.png` | Predict — result with disclaimer |
| `07-compare.png` | Compare |
| `08-market-explorer.png` | Market Explorer |
| `09-dataset-explorer.png` | Dataset Explorer |
| `10-ml-lab-metrics.png` | ML Laboratory — metrics |
| `11-ml-lab-charts.png` | ML Laboratory — charts |
| `12-history.png` | Prediction History |
| `13-pdf-report.png` | Generated PDF report |
| `14-admin-dashboard.png` | Admin Dashboard |
| `15-profile.png` | Profile |
| `16-dark-mode.png` | Any screen in dark mode |

## 17.8 Honest disclosure in the UI

The interface never presents output as more certain than it is:

* The SYNTHETIC-data provenance is shown on the landing page, the dataset
  explorer and beside results.
* Every prediction is accompanied by the disclaimer note stating the
  estimate comes from a model trained on a SYNTHETIC dataset and is not a
  professional valuation.
* The ML Laboratory labels the comparison algorithms as *academic
  comparisons*, and states that MLR is the deployed model.
* No invented market statistics, news tickers or "price trend" numbers are
  displayed anywhere in the UI.
