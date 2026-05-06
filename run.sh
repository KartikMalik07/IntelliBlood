#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# IntelliBlood — Start Backend + Frontend
# Usage: ./run.sh
# ─────────────────────────────────────────────────────────────────────────────

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo "🩸  IntelliBlood — Launching Services"
echo "────────────────────────────────────────"

# ── Activate venv if present ─────────────────────────────────────────────────
if [ -f "$ROOT/venv/bin/activate" ]; then
  source "$ROOT/venv/bin/activate"
  echo "✅  Python venv activated"
fi

# ── Backend ───────────────────────────────────────────────────────────────────
echo "🚀  Starting FastAPI backend on http://localhost:8000 ..."
cd "$ROOT"
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "    Backend PID: $BACKEND_PID"

# Give the backend a moment to start
sleep 2

# ── Frontend ──────────────────────────────────────────────────────────────────
echo "⚡  Starting Vite frontend on http://localhost:5173 ..."
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!
echo "    Frontend PID: $FRONTEND_PID"

echo ""
echo "────────────────────────────────────────"
echo "🩸  IntelliBlood is running!"
echo ""
echo "   Frontend : http://localhost:5173"
echo "   Backend  : http://localhost:8000"
echo "   API Docs : http://localhost:8000/docs"
echo ""
echo "   Streamlit (separate): streamlit run main.py"
echo "────────────────────────────────────────"
echo ""
echo "Press Ctrl+C to stop all services."

# Wait for both; kill both on Ctrl+C
trap "echo ''; echo 'Stopping...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM
wait $BACKEND_PID $FRONTEND_PID
