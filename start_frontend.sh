#!/usr/bin/env bash
# start_frontend.sh — install npm deps and run Next.js dev server

set -euo pipefail
cd "$(dirname "$0")/frontend"

echo "📦  Installing Node.js dependencies…"
npm install

echo ""
echo "🚀  Starting Next.js on http://localhost:3000"
echo ""

npm run dev
