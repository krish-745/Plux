#!/usr/bin/env bash
# DRAFT (T111 part b, not finished). One command, one line:  GREEN  or  RED: <failed steps>
# Needs the disposable test db:  scripts/test-db.sh up
# Fake mode only: no key, no spend. Run at each merge window; red stops merging (PLAN section 0).
set -u
cd "$(dirname "$0")/.."
PY="${PY:-python}"; export PY
eval "$(scripts/test-db.sh env)"
export PYTHONPATH=.
LOG="${GREEN_LOG_DIR:-evals/out/green}"; mkdir -p "$LOG"
fails=(); skips=0

step() {  # step <name> <cmd...>
  local name=$1; shift
  if "$@" >"$LOG/$name.log" 2>&1; then echo "ok   $name" >&2; else echo "FAIL $name (see $LOG/$name.log)" >&2; fails+=("$name"); fi
}

# 0. the db must be reachable, otherwise DB tests skip and "green" lies
scripts/test-db.sh status >/dev/null 2>&1 || { echo "RED: test db not reachable (scripts/test-db.sh up)"; exit 2; }

# 1. pytest with the test db. PYTEST_ARGS narrows it for a quick try (the full suite takes over an hour)
"$PY" -m pytest -q -rs -p no:cacheprovider ${PYTEST_ARGS:-prototype/api/tests} >"$LOG/pytest.log" 2>&1 || fails+=(pytest)
skips=$(grep -Eo '[0-9]+ skipped' "$LOG/pytest.log" | grep -Eo '[0-9]+' || echo 0); skips=${skips:-0}
# DB tests must run: any "Postgres not running" skip is a failure
grep -q "Postgres not running" "$LOG/pytest.log" && fails+=(pytest-db-skipped)

# 2. behaviour and journey, code tier (no --live)
step behaviour "$PY" -m evals.behaviour
step journey   "$PY" -m evals.journey

# 3. egress DB test, run alone so a failure is named
step egress "$PY" -m pytest -q -p no:cacheprovider prototype/api/tests/test_egress.py

# 4. Slots for suites that do not exist yet. NOT_BUILT is never a pass and never a skip: the line stays RED until each lands.
slot() { echo "NOT_BUILT $1" >&2; fails+=("$1:NOT_BUILT"); }
slot adobe-suite      # T140: replace with: step adobe "$PY" -m evals.adobe --require-all
slot egress-ui        # T112b: replace with the browser egress test

# TODO later: evals.memory and evals.routing (PLAN B-1.7), no *.sqlite check, per-step counts, skip budget

if [ ${#fails[@]} -eq 0 ]; then echo "GREEN: pytest, behaviour, journey, egress, adobe all pass ($skips skipped)"; exit 0
else echo "RED: ${fails[*]} ($skips skipped)"; exit 1; fi
