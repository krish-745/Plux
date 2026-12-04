#!/usr/bin/env bash
# Disposable Postgres 16 + pgvector for the test suites (T111 part a).
#   scripts/test-db.sh up      start it and wait until healthy
#   scripts/test-db.sh down    stop it and wipe it (tmpfs)
#   scripts/test-db.sh env     print the exports the suites need:  eval "$(scripts/test-db.sh env)"
#   scripts/test-db.sh status  exit 0 if reachable
set -euo pipefail
cd "$(dirname "$0")/.."
URL="postgresql://funda:funda@127.0.0.1:5435/funda_test"
dc() { docker compose -f docker-compose.test.yml --profile test "$@"; }
case "${1:-status}" in
  up)
    docker info >/dev/null 2>&1 || { echo "Docker is not running. Start Docker Desktop, then retry." >&2; exit 2; }
    dc up -d --wait testdb ;;
  down) dc down -v ;;
  env)
    echo "export P1_TEST_DB_ADMIN=$URL"
    echo "export LLM_FAKE=1" ;;
  status)  # needs psycopg: set PY to a venv python
    "${PY:-python}" - <<PY
import sys, psycopg
try:
    psycopg.connect("$URL", connect_timeout=3).close()
except Exception as e:
    print("test db not reachable:", e); sys.exit(1)
print("test db reachable")
PY
    ;;
  *) echo "usage: $0 up|down|env|status" >&2; exit 64 ;;
esac
