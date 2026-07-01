#!/usr/bin/env bash
# run.sh — Cross-platform startup script for macOS/Linux (YouTube Clipper)

# Exit immediately on errors
set -euo pipefail

# Get workspace root directory
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

# Clean up log files from previous runs
rm -f "$ROOT_DIR/backend.log" "$ROOT_DIR/frontend.log"

# Define cleanup function to terminate background servers on exit
cleanup() {
    echo ""
    echo "🛑  Shutting down backend and frontend servers..."
    if [ -n "${BACKEND_PID:-}" ]; then
        kill "$BACKEND_PID" 2>/dev/null || true
    fi
    if [ -n "${FRONTEND_PID:-}" ]; then
        kill "$FRONTEND_PID" 2>/dev/null || true
    fi
    echo "✅  Shutdown complete."
    exit 0
}

# Trap Ctrl+C (SIGINT) and SIGTERM to run cleanup
trap cleanup SIGINT SIGTERM

echo "========================================================"
echo "🎨 Starting YouTube Clipper Local Deployment"
echo "========================================================"

# --- 1. Start Backend ---
echo "🐍 [1/2] Starting Backend (FastAPI)..."
cd "$ROOT_DIR/backend"

# Detect virtual environment
if [ -d ".venv" ]; then
    echo "  -> Activating virtual environment (.venv)..."
    source .venv/bin/activate
elif [ -d "venv" ]; then
    echo "  -> Activating virtual environment (venv)..."
    source venv/bin/activate
else
    echo "  -> No virtual environment found. Using system Python..."
    # Add user python bins to PATH as done in start_backend.sh
    export PATH="$HOME/Library/Python/3.9/bin:$HOME/.local/bin:$PATH"
fi

echo "  -> Checking backend dependencies..."
python3 -m pip install -r requirements.txt --quiet

echo "  -> Launching Uvicorn server in background..."
# Run FastAPI with reload enabled, outputting to backend.log
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload > "$ROOT_DIR/backend.log" 2>&1 &
BACKEND_PID=$!

# --- 2. Start Frontend ---
echo "⚛️  [2/2] Starting Frontend (Next.js)..."
cd "$ROOT_DIR/frontend"

echo "  -> Checking Node.js dependencies..."
npm install --no-audit --no-fund --quiet

echo "  -> Launching Next.js dev server in background..."
# Run frontend dev server, outputting to frontend.log
npm run dev > "$ROOT_DIR/frontend.log" 2>&1 &
FRONTEND_PID=$!

# --- 3. Health Check / Status verification ---
cd "$ROOT_DIR"
echo "⏳ Waiting for servers to bind to ports..."

check_port() {
    local host=$1
    local port=$2
    if command -v nc >/dev/null 2>&1; then
        nc -z "$host" "$port" >/dev/null 2>&1
    elif command -v curl >/dev/null 2>&1; then
        curl -s -I "http://$host:$port" >/dev/null 2>&1
    else
        # Fallback if tools are missing
        sleep 0.2
        return 0
    fi
}

# Wait up to 30 seconds for both ports to open
SUCCESS=0
for i in {1..30}; do
    # Verify both PIDs are still alive
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
        echo "❌ Backend server failed to start. View backend.log for details."
        cleanup
    fi
    if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
        echo "❌ Frontend server failed to start. View frontend.log for details."
        cleanup
    fi

    if check_port localhost 8000 && check_port localhost 3000; then
        SUCCESS=1
        break
    fi
    sleep 1
done

if [ "$SUCCESS" -eq 1 ]; then
    echo -e "\n========================================================"
    echo -e "🚀  Application is running!"
    echo -e "    Frontend:   \033[1;36mhttp://localhost:3000\033[0m"
    echo -e "    Backend:    \033[1;36mhttp://localhost:8000\033[0m"
    echo -e "    Docs:       \033[1;36mhttp://localhost:8000/docs\033[0m"
    echo -e "========================================================"
    echo -e "📝 Logs are saved to backend.log and frontend.log"
    echo -e "🛑 Press Ctrl+C to stop both servers"
    echo -e "========================================================\n"
else
    echo "⚠️  Startup timed out. One or both servers didn't respond in time."
    echo "Check backend.log and frontend.log for error details."
fi

# Keep script running to maintain logs/servers running. If a process dies, exit.
wait "$BACKEND_PID" "$FRONTEND_PID"
