#!/bin/bash
# base-check.sh: stop work from landing on the wrong base or under a tool's name.
# Fails when the current branch
#   - is named codex/* (or any tool prefix): branches are wbs/<stream>.<package>-<slug> (D007)
#   - contains the frozen prototype 1.1 tip but is not on the allowlist below
# Warns when the branch is far behind the integration base named in ops/branches.md.
# Usage: scripts/base-check.sh [branch]   (default: current branch)
set -u
branch="${1:-$(git rev-parse --abbrev-ref HEAD)}"
fail=0
name="${branch#origin/}"

case "$name" in
  codex/*|claude/*|cursor/*|copilot/*)
    if [ "${name%%/*}" = "codex" ]; then
      echo "FAIL $branch: branches are wbs/<stream>.<package>-<slug> (D007). Rename: git branch -m $branch wbs/<stream>.<package>-<slug>"
      fail=1
    fi ;;
esac

P11=origin/wbs/2.5-prototype-1-1
# Branches that predate PRD v2 and are being folded in by a merge ticket; nothing new may join this list.
allow='^(wbs/2\.5-prototype-1-1|wbs/2\.7-t089-.*|wbs/2\.8-t090-.*|wbs/4\.1-base-reconcile)$'
if git rev-parse -q --verify "$P11" >/dev/null && git merge-base --is-ancestor "$P11" "$branch" 2>/dev/null; then
  if ! echo "$name" | grep -Eq "$allow"; then
    echo "FAIL $branch: built on the frozen prototype 1.1 ($P11). Port the change onto the integration base in ops/branches.md instead."
    fail=1
  fi
fi

base=$(git show origin/main:ops/branches.md 2>/dev/null | sed -n 's/^integration_base: *`\{0,1\}\([^` ]*\)`\{0,1\}.*/\1/p' | head -1)
if [ -n "$base" ] && git rev-parse -q --verify "$base" >/dev/null; then
  behind=$(git rev-list --count "$branch..$base" 2>/dev/null || echo 0)
  [ "$behind" -gt 30 ] && echo "WARN $branch is $behind commits behind the integration base $base: merge it in before you build more."
fi

[ $fail -eq 0 ] && echo "OK $branch"
exit $fail
