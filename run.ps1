# run.ps1 — Startup script for Windows PowerShell (YouTube Clipper)

$host.ui.RawUI.WindowTitle = "YouTube Clipper Launcher"

Write-Host "========================================================" -ForegroundColor Magenta
Write-Host "🎨 Starting YouTube Clipper Local Deployment" -ForegroundColor Magenta
Write-Host "========================================================" -ForegroundColor Magenta

# Clean up log files from previous runs
if (Test-Path "backend.log") { Remove-Item "backend.log" }
if (Test-Path "frontend.log") { Remove-Item "frontend.log" }

# --- 1. Start Backend ---
Write-Host "🐍 [1/2] Starting Backend (FastAPI)..." -ForegroundColor Yellow
Push-Location backend

# Detect virtual environment and activate
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "  -> Activating virtual environment (.venv)..."
    & .venv\Scripts\Activate.ps1
} elseif (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "  -> Activating virtual environment (venv)..."
    & venv\Scripts\Activate.ps1
} else {
    Write-Host "  -> No virtual environment found. Using system Python..."
}

Write-Host "  -> Checking backend dependencies..."
pip install -r requirements.txt --quiet

Write-Host "  -> Launching Uvicorn server in a separate window..."
# Run backend in a new console window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$Host.UI.RawUI.WindowTitle = 'ViralClips Backend'; python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload" -WindowStyle Normal

Pop-Location

# --- 2. Start Frontend ---
Write-Host "⚛️  [2/2] Starting Frontend (Next.js)..." -ForegroundColor Yellow
Push-Location frontend

Write-Host "  -> Checking Node.js dependencies..."
npm install --no-audit --no-fund --quiet

Write-Host "  -> Launching Next.js dev server in a separate window..."
# Run frontend in a new console window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$Host.UI.RawUI.WindowTitle = 'ViralClips Frontend'; npm run dev" -WindowStyle Normal

Pop-Location

# --- 3. Health Check / Success message ---
Write-Host "⏳ Waiting for servers to start..." -ForegroundColor Gray
Start-Sleep -Seconds 5

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host "🚀  Application is running!" -ForegroundColor Green
Write-Host "    Frontend:   http://localhost:3000" -ForegroundColor Cyan
Write-Host "    Backend:    http://localhost:8000" -ForegroundColor Cyan
Write-Host "    Docs:       http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Green
Write-Host "Close the separate PowerShell windows to stop the servers."
Write-Host "========================================================`n"

# Pause execution
Read-Host -Prompt "Press Enter to exit..."
