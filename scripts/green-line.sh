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

# 1. pytest. TODO: confirm the path set (prototype/api/tests + engine + bank + evals/tests?)
"$PY" -m pytest -q -rs -p no:cacheprovider prototype/api/tests >"$LOG/pytest.log" 2>&1 || fails+=(pytest)
skips=$(grep -Eo '[0-9]+ skipped' "$LOG/pytest.log" | grep -Eo '[0-9]+' || echo 0); skips=${skips:-0}
# DB tests must run: any "Postgres not running" skip is a failure
grep -q "Postgres not running" "$LOG/pytest.log" && fails+=(pytest-db-skipped)

# 2. behaviour and journey, code tier (no --live)
step behaviour "$PY" -m evals.behaviour
step journey   "$PY" -m evals.journey

# 3. egress test (also inside step 1; run alone so a failure is named)
step egress "$PY" -m pytest -q -p no:cacheprovider prototype/api/tests/test_egress.py

# 4. Adobe suite, all eight cases, blocked counts as a failure
step adobe "$PY" -m evals.adobe --require-all

# TODO: evals.memory and evals.routing (PLAN B-1.7 lists them); not in the T111 brief, tech lead to say
# TODO: check no *.sqlite file appeared (PLAN B-1.7)
# TODO: pass/skip counts per step in the line; skip budget (fail if skips rise above a recorded number)
# TODO: anonymity-check.sh and the CI egress test once they exist

if [ ${#fails[@]} -eq 0 ]; then echo "GREEN: pytest, behaviour, journey, egress, adobe all pass ($skips skipped)"; exit 0
else echo "RED: ${fails[*]} ($skips skipped)"; exit 1; fi
