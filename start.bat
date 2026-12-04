@echo off
setlocal EnableExtensions
title PROPINTEL AI - Launcher
cd /d "%~dp0"

echo ============================================================
echo    PROPINTEL AI - India Real Estate Price Prediction
echo    Starting the application...
echo ============================================================
echo.

REM ---------- 1. Backend Python environment ----------
if not exist "backend\.venv\Scripts\python.exe" (
  echo [1/3] First run: creating the Python environment...
  py -3 -m venv backend\.venv 2>nul || python -m venv backend\.venv
  echo       Installing backend packages ^(this can take a few minutes^)...
  call "backend\.venv\Scripts\activate.bat"
  python -m pip install --upgrade pip >nul 2>&1
  pip install -r backend\requirements.txt
) else (
  echo [1/3] Python environment is ready.
)

REM ---------- 2. Frontend packages ----------
if not exist "frontend\node_modules" (
  echo [2/3] First run: installing website packages ^(this can take a few minutes^)...
  call npm --prefix frontend install
) else (
  echo [2/3] Website packages are ready.
)

REM ---------- 3. Start the two servers ----------
echo [3/3] Starting the backend server and the website...
start "PROPINTEL AI - backend"  cmd /k backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
start "PROPINTEL AI - website"  cmd /k npm --prefix frontend run dev

echo.
echo Waiting for the servers to come up...
timeout /t 9 /nobreak >nul
start "" "http://localhost:5173"

echo.
echo ============================================================
echo    The app is starting in your browser.
echo.
echo      Website .......... http://localhost:5173
echo      API docs ......... http://localhost:8000/docs
echo      Admin login ...... admin@propintel.ai / Admin@12345
echo.
echo    To STOP the app, just close the two black
echo    "PROPINTEL AI" windows.
echo ============================================================
echo.
pause
