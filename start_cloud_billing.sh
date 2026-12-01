#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "==================================================="
echo "  Octoide Solutions - Cloud Billing Dashboard"
echo "==================================================="
echo ""

if [ ! -x "backend/.venv/bin/python" ]; then
  echo "[1/4] Creating Python virtual environment..."
  python3 -m venv backend/.venv
  echo "[2/4] Installing Django dependencies..."
  backend/.venv/bin/pip install -r backend/requirements.txt
fi

echo "[3/4] Applying database migrations..."
(cd backend && .venv/bin/python manage.py migrate)

if [ ! -d "frontend/node_modules" ]; then
  echo "[4/4] Installing React frontend dependencies..."
  (cd frontend && npm install)
fi

cleanup() {
  echo ""
  echo "Stopping Cloud Billing servers..."
  [ -n "${BACKEND_PID:-}" ] && kill "$BACKEND_PID" 2>/dev/null || true
  [ -n "${FRONTEND_PID:-}" ] && kill "$FRONTEND_PID" 2>/dev/null || true
  exit 0
}
trap cleanup INT TERM

echo ""
echo "Starting Django Backend (http://127.0.0.1:8000)..."
(cd backend && .venv/bin/python manage.py runserver 0.0.0.0:8000) &
BACKEND_PID=$!

sleep 2

echo "Starting React Frontend (http://localhost:5174)..."
(cd frontend && npm run dev) &
FRONTEND_PID=$!

sleep 2
if command -v open >/dev/null 2>&1; then
  open "http://localhost:5174" >/dev/null 2>&1 || true
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "http://localhost:5174" >/dev/null 2>&1 || true
fi

echo ""
echo "Cloud Billing Dashboard is running at http://localhost:5174"
echo "Press Ctrl+C to stop both servers."
wait
