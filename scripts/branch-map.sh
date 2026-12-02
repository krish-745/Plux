#!/bin/bash
# branch-map.sh: one line per remote branch, newest first, for refreshing ops/branches.md at each merge window.
# Columns: last commit date, branch, ahead/behind main, behind the integration base, frozen-base flag, top changed dirs.
#   P11full  = contains the frozen prototype 1.1 tip (scripts/base-check.sh fails these unless allowlisted)
#   P11part  = shares prototype 1.x history that main doesn't have
# Usage: git fetch --prune && scripts/branch-map.sh [--since 2026-11-25]
set -u
since="${2:-}"
[ "${1:-}" = "--since" ] || since=""
P11=origin/wbs/2.5-prototype-1-1
base=$(git show origin/main:ops/branches.md 2>/dev/null | sed -n 's/^integration_base: *`\{0,1\}\([^` ]*\)`\{0,1\}.*/\1/p' | head -1)
echo "# integration base: ${base:-none} $(git rev-parse --short "${base:-HEAD}" 2>/dev/null)"
for b in $(git for-each-ref --format='%(refname:short)' refs/remotes/origin | grep -v '^origin$' | grep -v HEAD); do
  last=$(git log -1 --format=%cs "$b")
  if [ -n "$since" ] && [ "$last" \< "$since" ]; then continue; fi
  mb=$(git merge-base "$b" origin/main)
  ahead=$(git rev-list --count origin/main.."$b")
  behind=$(git rev-list --count "$b"..origin/main)
  if git merge-base --is-ancestor "$P11" "$b" 2>/dev/null; then p="P11full"; else
    pm=$(git merge-base "$P11" "$b" 2>/dev/null)
    if [ -z "$pm" ] || git merge-base --is-ancestor "$pm" origin/main; then p="-"; else p="P11part"; fi
  fi
  bb="-"
  if [ -n "$base" ]; then bb="base-$(git rev-list --count "$b".."$base")"; fi
  dirs=$(git diff --dirstat=files,8 "$mb" "$b" 2>/dev/null | awk '{print $2}' | cut -d/ -f1-2 | sort -u | head -5 | tr '\n' ' ')
  echo "$last $b main+$ahead/-$behind $bb $p | $dirs"
done | sort -r
