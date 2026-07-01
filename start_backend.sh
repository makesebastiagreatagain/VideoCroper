#!/usr/bin/env bash
# start_backend.sh — install deps and run FastAPI dev server

set -euo pipefail
cd "$(dirname "$0")/backend"

# Add user bin to PATH so yt-dlp, uvicorn etc. are found after pip install
export PATH="$HOME/Library/Python/3.9/bin:$HOME/.local/bin:$PATH"

echo "📦  Installing Python dependencies…"
python3 -m pip install -r requirements.txt --quiet

echo ""
echo "🚀  Starting FastAPI on http://localhost:8000"
echo "📖  Docs: http://localhost:8000/docs"
echo ""

python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
