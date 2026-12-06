#!/usr/bin/env bash
# Warm the demo up before anyone watches: checks the API flags, fills the API's caches and makes the web dev server
# compile every demo page once. Takes about a minute.
#   scripts/demo/warmup.sh                       # API on :8003, web on :5192
#   API=http://127.0.0.1:8099 WEB=http://localhost:3000 scripts/demo/warmup.sh
# Exits nonzero when any API call isn't 200. Web pages are reported but don't fail the run.
set -euo pipefail

API="${API:-${1:-http://127.0.0.1:8003}}"
WEB="${WEB:-${2:-http://localhost:5192}}"
STUDENTS=(N01 C011 S037)

# GET a URL; prints "<status> <seconds>" (status 000 when it couldn't connect or timed out).
hit() {
  local out
  out="$(curl -s -o /dev/null -w '%{http_code} %{time_total}' --max-time "$2" "$1" 2>/dev/null)" || true
  echo "${out:-000 0}"
}

failed=0

read -r code secs <<<"$(hit "$API/api/board/students" 30)"
printf '%s %6.2fs  %s\n' "$code" "$secs" "/api/board/students"
if [ "$code" = "000" ]; then
  echo "No API at $API: start it with scripts/demo/start-api.sh"
  exit 1
elif [ "$code" != "200" ]; then
  echo "Board live routes are off: start the API with scripts/demo/start-api.sh (FUNDA_BOARD_RUNTIME=1)"
  exit 1
fi

for sid in "${STUDENTS[@]}"; do
  for path in "today?minutes=10" plan/days plan/week plan/semester model packs deck notebook; do
    read -r code secs <<<"$(hit "$API/api/students/$sid/$path" 90)"
    printf '%s %6.2fs  %s\n' "$code" "$secs" "/api/students/$sid/$path"
    if [ "$code" != "200" ]; then
      failed=1
      if [ "$path" = "deck" ] && [ "$code" = "403" ]; then
        echo "The deck is off: start the API with scripts/demo/start-api.sh (P1_DAILY_CHALLENGE=1)"
      fi
    fi
  done
done

for sid in "${STUDENTS[@]}"; do
  for page in "riffs/today/v3?sid=$sid" "riffs/plan/v3?sid=$sid&d=today" "riffs/plan/v3?sid=$sid&d=week" \
              "riffs/arena/v2?sid=$sid" "riffs/you/v2?sid=$sid" "riffs/notebook/v2?sid=$sid" \
              "riffs/cards/v2?sid=$sid" "mvp?sid=$sid"; do
    read -r code secs <<<"$(hit "$WEB/$page" 90)"
    printf '%s %6.2fs  web /%s\n' "$code" "$secs" "$page"
  done
done

if [ "$failed" -ne 0 ]; then
  echo "warmup: some API calls failed (see above)"
  exit 1
fi
echo "warmup: all API calls 200"
