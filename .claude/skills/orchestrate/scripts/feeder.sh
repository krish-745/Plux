#!/usr/bin/env bash
# Fan-out feeder, run by a Sol: launch Luna chunk lanes <PREFIX>01..<PREFIX>N (lane files in $TASK_DIR/lanes/),
# keeping at most MAX (4) working, GAP (45) s apart, pausing while the proxy shows errors. Lanes report to COORD (the Sol).
# Usage: TASK_DIR=/tmp/<task> WT=<shared worktree> COORD=$HC_TERMINAL_ID PREFIX=D-LC N=32 [START=1] [MAX=4] [GAP=45] bash feeder.sh
set -u
: "${TASK_DIR:?set TASK_DIR}" "${WT:?set WT}" "${COORD:?set COORD}" "${PREFIX:?set PREFIX}" "${N:?set N}"
MAX=${MAX:-4}; GAP=${GAP:-45}
HERE="$(cd "$(dirname "$0")" && pwd)"
low="$(echo "$PREFIX" | tr 'A-Z' 'a-z')"
i=${START:-1}
while test "$i" -le "$N"; do
  n=$(hc ls | grep -o "\"name\":\"${low}[0-9]*\"[^}]*\"status\":\"working\"" | wc -l | tr -d ' ')
  err=$(tail -200 ~/.cli-proxy-api/logs/main.log 2>/dev/null | grep -cE ' 429 | 502 |disconnected')
  if test "$n" -lt "$MAX" && test "$err" -le 3; then
    c=$(printf '%02d' "$i")
    TASK_DIR="$TASK_DIR" WT="$WT" COORD="$COORD" bash "$HERE/launch.sh" "$PREFIX$c" gpt-6-luna | tail -1
    echo "launched $PREFIX$c at $(date +%H:%M:%S) (working $n, proxy errors $err)"
    i=$((i + 1))
  fi
  sleep "$GAP"
done
echo "all $N launched"
