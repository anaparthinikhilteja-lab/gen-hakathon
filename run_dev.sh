#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -d "$ROOT_DIR/.tools/node/bin" ]; then
  export PATH="$ROOT_DIR/.tools/node/bin:$PATH"
fi

echo "Starting AegisSwarm Backend (FastAPI on http://127.0.0.1:8000)..."
(cd "$ROOT_DIR/backend" && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACK_PID=$!

echo "Starting AegisSwarm Frontend (Vite on http://127.0.0.1:5173)..."
(cd "$ROOT_DIR/frontend" && npm run dev -- --host 127.0.0.1 --port 5173) &
FRONT_PID=$!

trap 'kill $BACK_PID $FRONT_PID 2>/dev/null || true' EXIT INT TERM
wait
