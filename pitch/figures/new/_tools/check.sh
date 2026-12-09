#!/usr/bin/env bash
# Gate for figure families before a push. Usage: bash _tools/check.sh <family>...  (run from pitch/figures/new)
set -u
fail=0
repo="$(git rev-parse --show-toplevel)"
terms=$(grep -E '^\s+- name:' "$repo/team.yaml" | sed -E 's/.*name:\s*//')
for f in "$@"; do
  for s in "$f"/*.svg; do
    python -I -c "import sys,xml.dom.minidom as m; m.parse(sys.argv[1])" "$s" 2>/dev/null || { echo "BAD XML $s"; fail=1; }
  done
  h=$(grep -rnoE 'C:/Users|Predator|/home/|Downloads|—|\bshe\b|\bher\b' "$f" --include=*.svg --include=*.html | head -5)
  [ -n "$h" ] && { echo "$h"; fail=1; }
  while IFS= read -r t; do
    [ -z "$t" ] && continue
    n=$(grep -rIli -F "$t" "$f")
    [ -n "$n" ] && { echo "NAME in $n"; fail=1; }
  done <<< "$terms"
done
[ $fail -eq 0 ] && echo "PASS $*" || echo "FAIL"
exit $fail
