# PROPINTEL AI — India Real Estate Price Prediction & Intelligent Property Analytics Platform

A production-quality full-stack machine learning web application for predicting residential property prices across Indian cities using **Multiple Linear Regression**.

## Tech Stack
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS, Recharts, React Hook Form, Zod, Lucide React
- **Backend**: FastAPI, Pydantic, SQLAlchemy, Alembic, PyJWT, Passlib/bcrypt, ReportLab
- **Machine Learning**: Scikit-learn (`LinearRegression`, `Ridge`, `DecisionTreeRegressor`, `RandomForestRegressor`), Pandas, NumPy, Joblib
- **Database**: PostgreSQL (production) / SQLite (zero-config local development)

## Quick Start

### 1. Generate Dataset & Train Model
```bash
backend/.venv/Scripts/python.exe ml/generate_dataset.py
backend/.venv/Scripts/python.exe ml/train.py
```

### 2. Run Backend
```bash
cd backend
.venv/Scripts/uvicorn.exe app.main:app --reload --port 8000
```

### 3. Run Frontend
```bash
cd frontend
npm run dev
```

## Demo Credentials
- **Standard User**: `demo@propintel.ai` / `Demo@123`
- **Admin User**: `admin@propintel.ai` / `Admin@123`
