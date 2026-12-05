#!/usr/bin/env bash
# Demo/dev run without Docker images (D02): Postgres on 5433, the API on 8000, the web app on 5190.
# The API reads prototype/.env itself (never overriding what is already set). Ctrl-C stops both servers.
#   scripts/dev-up.sh            start everything
#   scripts/dev-up.sh --reset    also put every seed student back to the start (POST /api/admin/reset)
# Env: PY (python with the backend deps; default .venv or python), API_PORT, WEB_PORT,
#      DEMO_HIDE_UNBUILT=0 to show unbuilt features, STRICT_LIVE=0 to allow sample data when the API is down.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-5190}"
if [ -z "${PY:-}" ]; then
  for p in .venv/Scripts/python.exe .venv/bin/python; do [ -x "$p" ] && PY="$p" && break; done
  PY="${PY:-python}"
fi

# Postgres: reuse a running server on 5433; otherwise start the existing container (never builds an image)
if ! "$PY" -c "import socket; socket.create_connection(('127.0.0.1', 5433), 2)" 2>/dev/null; then
  echo "Postgres is not on 5433: starting the existing container funda-db-1"
  docker start funda-db-1 >/dev/null
  for _ in $(seq 1 30); do
    "$PY" -c "import socket; socket.create_connection(('127.0.0.1', 5433), 2)" 2>/dev/null && break
    sleep 1
  done
fi

pids=()
trap 'kill "${pids[@]}" 2>/dev/null || true' EXIT INT TERM

echo "API  -> http://127.0.0.1:$API_PORT (log: .dev-api.log)"
ROOT="$(pwd -W 2>/dev/null || pwd)"  # a Windows path for a Windows python under Git Bash
SEP="$("$PY" -c "import os; print(os.pathsep)")"
PYTHONPATH="$ROOT$SEP$ROOT/kb/src${PYTHONPATH:+$SEP$PYTHONPATH}" "$PY" -m uvicorn prototype.api.main:app \
  --host 127.0.0.1 --port "$API_PORT" > .dev-api.log 2>&1 &
pids+=($!)

# the first start loads the graph and seeds the students: wait for the API before the web app proxies to it
for i in $(seq 1 600); do
  if "$PY" -c "import urllib.request as u; u.urlopen('http://127.0.0.1:$API_PORT/api/students', timeout=3)" 2>/dev/null; then
    echo "API ready after ${i}s"; break
  fi
  kill -0 "${pids[0]}" 2>/dev/null || { echo "API stopped; last lines of .dev-api.log:"; tail -20 .dev-api.log; exit 1; }
  sleep 1
done

if [ "${1:-}" = "--reset" ]; then
  "$PY" -c "import urllib.request as u; u.urlopen(u.Request('http://127.0.0.1:$API_PORT/api/admin/reset', method='POST'), timeout=600)"
  echo "seed students reset"
fi

echo "Web  -> http://127.0.0.1:$WEB_PORT (log: .dev-web.log)"
(cd frontend && NEXT_TELEMETRY_DISABLED=1 FUNDA_API="http://127.0.0.1:$API_PORT" \
  NEXT_PUBLIC_DEMO_HIDE_UNBUILT="${DEMO_HIDE_UNBUILT:-1}" NEXT_PUBLIC_STRICT_LIVE="${STRICT_LIVE:-1}" \
  pnpm exec next dev -p "$WEB_PORT" > ../.dev-web.log 2>&1) &
pids+=($!)
echo "Both running. Ctrl-C stops them."
wait
