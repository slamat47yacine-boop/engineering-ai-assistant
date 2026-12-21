#!/usr/bin/env bash
set -e

BASE_DIR="$HOME/ai-system"
source "$BASE_DIR/.venv/bin/activate"

echo "[1/3] Starting FastAPI engine on http://127.0.0.1:8000 ..."
python "$BASE_DIR/code/templates/engine/api_base.py" > /tmp/ai_api.log 2>&1 &
API_PID=$!

echo "[2/3] Starting Web Dashboard on http://127.0.0.1:5500 ..."
python3 -m http.server 5500 --directory "$BASE_DIR/code/templates/web" > /tmp/ai_web.log 2>&1 &
WEB_PID=$!

cleanup() {
  echo ""
  echo "Stopping background services..."
  kill $API_PID $WEB_PID 2>/dev/null || true
}
trap cleanup EXIT

sleep 1.5
echo "[3/3] Launching Desktop App (close the window to stop everything)..."
python "$BASE_DIR/code/templates/desktop/app_base.py"
