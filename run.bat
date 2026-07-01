@echo off
:: run.bat — Startup script for Windows Command Prompt (YouTube Clipper)
setlocal enabledelayedexpansion

title YouTube Clipper Launcher

echo ========================================================
echo 🎨 Starting YouTube Clipper Local Deployment
echo ========================================================

:: Clean up log files from previous runs if they exist
if exist backend.log del backend.log
if exist frontend.log del frontend.log

:: --- 1. Start Backend ---
echo 🐍 [1/2] Starting Backend (FastAPI)...
cd backend

:: Detect virtual environment and activate
if exist .venv\Scripts\activate.bat (
    echo   -^> Activating virtual environment (.venv)...
    call .venv\Scripts\activate.bat
) else if exist venv\Scripts\activate.bat (
    echo   -^> Activating virtual environment (venv)...
    call venv\Scripts\activate.bat
) else (
    echo   -^> No virtual environment found. Using system Python...
)

echo   -^> Checking backend dependencies...
pip install -r requirements.txt --quiet

echo   -^> Launching Uvicorn server in a separate window...
# Open in a separate command prompt window to keep main terminal clean and allow logging
start "ViralClips Backend" cmd /c "title ViralClips Backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

cd ..

:: --- 2. Start Frontend ---
echo ⚛️  [2/2] Starting Frontend (Next.js)...
cd frontend

echo   -^> Checking Node.js dependencies...
call npm install --no-audit --no-fund --quiet

echo   -^> Launching Next.js dev server in a separate window...
start "ViralClips Frontend" cmd /c "title ViralClips Frontend && npm run dev"

cd ..

:: --- 3. Health Check / Success message ---
echo ⏳ Waiting for servers to start (5 seconds)...
timeout /t 5 /nobreak >nul

echo ========================================================
echo 🚀  Application is running!
echo     Frontend:   http://localhost:3000
echo     Backend:    http://localhost:8000
echo     Docs:       http://localhost:8000/docs
echo ========================================================
echo Close the separate command windows to stop the servers.
echo ========================================================

pause
