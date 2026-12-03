#!/bin/bash
# Close finished lanes whose report you've read: end the program, then remove the terminal.
# Usage: close-lanes.sh <lane-name> [lane-name ...]
# Only pass lanes whose report file exists and you've reviewed. Reports stay in $TASK_DIR/reports.
for t in "$@"; do
  hc kill "$t" >/dev/null 2>&1
  if hc rm "$t" >/dev/null 2>&1; then echo "closed $t"; else echo "could not remove $t (still running?)"; fi
done
