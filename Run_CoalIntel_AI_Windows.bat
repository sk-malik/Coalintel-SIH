@echo off
setlocal EnableExtensions EnableDelayedExpansion
title CoalIntel AI - Windows Launcher

REM ============================================================
REM CoalIntel AI - One-click Windows launcher
REM Double-click this file to start the complete application.
REM ============================================================

cd /d "%~dp0"

echo.
echo ============================================================
echo                 CoalIntel AI
echo        From Documents to Decisions
echo ============================================================
echo.

REM ---- Check Python ------------------------------------------------
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found on PATH.
    echo.
    echo Install Python 3.10 or newer from:
    echo https://www.python.org/downloads/
    echo Make sure "Add Python to PATH" is selected.
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%V in ('python --version 2^>^&1') do set "PYVER=%%V"
echo [OK] !PYVER!

REM ---- Create local virtual environment ---------------------------
if not exist "venv\Scripts\python.exe" (
    echo.
    echo [1/4] Creating the project virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Could not create the virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [OK] Virtual environment already exists.
)

set "PYTHON_EXE=%CD%\venv\Scripts\python.exe"

REM ---- Install / update dependencies ------------------------------
REM A marker avoids running pip on every normal launch.
if not exist "venv\.coalintel_requirements_installed" (
    echo.
    echo [2/4] Installing Python dependencies...
    echo This may take a few minutes on the first run.
    "%PYTHON_EXE%" -m pip install --upgrade pip
    if errorlevel 1 (
        echo [ERROR] pip upgrade failed.
        pause
        exit /b 1
    )

    "%PYTHON_EXE%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Dependency installation failed.
        echo.
        echo If a package installation error appears above, copy it and
        echo send it to me so I can help fix the environment.
        pause
        exit /b 1
    )
    type nul > "venv\.coalintel_requirements_installed"
) else (
    echo [OK] Python dependencies are installed.
)

REM ---- Ensure training data/model exists --------------------------
if not exist "ml\saved_model\classifier.joblib" goto TRAIN_MODEL
if not exist "ml\saved_model\vectorizer.joblib" goto TRAIN_MODEL
if not exist "ml\saved_model\training_info.json" goto TRAIN_MODEL
goto MODEL_READY

:TRAIN_MODEL
echo.
echo [3/4] Preparing the AI classifier...
if not exist "dataset\mining_documents.csv" (
    echo Generating the training dataset...
    "%PYTHON_EXE%" -m dataset.generate_dataset
    if errorlevel 1 (
        echo [ERROR] Dataset generation failed.
        pause
        exit /b 1
    )
)
"%PYTHON_EXE%" -m ml.train
if errorlevel 1 (
    echo [ERROR] Model training failed.
    pause
    exit /b 1
)

:MODEL_READY
echo [OK] AI model is ready.

REM ---- Optional Tesseract check -----------------------------------
where tesseract >nul 2>&1
if errorlevel 1 (
    echo.
    echo [WARNING] Tesseract OCR was not found on PATH.
    echo          Normal digital PDFs can still work.
    echo          Scanned PDFs/images need Tesseract OCR installed.
    echo.
)

REM ---- Check if port 8000 is already in use -----------------------
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c=Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue; if($c){exit 0}else{exit 1}"
if not errorlevel 1 (
    echo.
    echo [OK] CoalIntel AI is already running on port 8000.
    goto OPEN_BROWSER
)

REM ---- Start FastAPI ------------------------------------------------
echo.
echo [4/4] Starting CoalIntel AI...
echo.
echo The server window will stay open while the application runs.
echo Do not close that window until you finish using CoalIntel AI.
echo.

start "CoalIntel AI Server" cmd /k ""%PYTHON_EXE%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

REM ---- Wait until the API responds ---------------------------------
echo Waiting for the server to start...
set "READY="
for /L %%N in (1,1,30) do (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "try{$r=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2;if($r.StatusCode -eq 200){exit 0}else{exit 1}}catch{exit 1}"
    if not errorlevel 1 (
        set "READY=1"
        goto SERVER_READY
    )
    timeout /t 1 /nobreak >nul
)

if not defined READY (
    echo.
    echo [ERROR] The server did not become ready within 30 seconds.
    echo Check the "CoalIntel AI Server" window for the error.
    pause
    exit /b 1
)

:SERVER_READY
echo.
echo ============================================================
echo             CoalIntel AI is RUNNING
echo ============================================================
echo.
echo App:       http://127.0.0.1:8000/
echo API Docs:  http://127.0.0.1:8000/docs
echo Login:     admin / admin123
echo.
echo Opening the application in your default browser...
echo.

:OPEN_BROWSER
start "" "http://127.0.0.1:8000/"

echo.
echo You can minimize this window.
echo To stop the server, close the "CoalIntel AI Server" window.
echo.
timeout /t 3 /nobreak >nul
exit /b 0
