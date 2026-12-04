#!/bin/bash
# Peek at every live child lane's visible screen (no scrolling, safe while working).
# Usage: peek.sh [lines]   (default 7 meaningful lines per lane)
N="${1:-7}"
for t in $(hc ls --json 2>/dev/null | python3 "$(dirname "$0")/children.py" "${HC_TERMINAL_ID:-}"); do
  echo "=== $t"
  hc read --lines 0 "$t" 2>/dev/null | grep -v '^\s*$' \
    | grep -v 'esc to interrupt\|Ask Codex\|for shortcuts\|^\[hc\]\|Tip: ' | tail -"$N" | cut -c1-200
done
