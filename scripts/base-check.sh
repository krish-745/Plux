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

# The integration base: the line in ops/branches.md on main, else 6.4 (D021), else main.
ref=$(git show origin/main:ops/branches.md 2>/dev/null | sed -n 's/^integration_base: *`\{0,1\}\([^` ]*\)`\{0,1\}.*/\1/p' | head -1)
git rev-parse -q --verify "${ref:-x}" >/dev/null || ref=origin/wbs/6.4-unified-backend
git rev-parse -q --verify "$ref" >/dev/null || ref=origin/main

P11=origin/wbs/2.5-prototype-1-1
# Branches that predate PRD v2 and are being folded in by a merge ticket; nothing new may join this list.
allow='^(wbs/2\.5-prototype-1-1|wbs/2\.7-t089-.*|wbs/2\.8-t090-.*|wbs/4\.1-base-reconcile)$'
# Since Merge-1 (2 Dec) the base itself carries prototype 1.1, so a branch is fine when it carries the base too.
if git rev-parse -q --verify "$P11" >/dev/null && git merge-base --is-ancestor "$P11" "$branch" 2>/dev/null \
   && ! git merge-base --is-ancestor "$ref" "$branch" 2>/dev/null; then
  if ! echo "$name" | grep -Eq "$allow"; then
    echo "FAIL $branch: built on the frozen prototype 1.1 ($P11) without the integration base ($ref). Merge the base in, or port the change onto it."
    fail=1
  fi
fi

# Lab branches (wbs/<stream>.lab-<slug>) are for testing and never merge; findings go through the product lead.
for lab in $(git for-each-ref --format='%(refname:short)' 'refs/remotes/origin/wbs/*.lab-*' 'refs/heads/wbs/*.lab-*' 2>/dev/null); do
  labname="${lab#origin/}"
  [ "$labname" = "$name" ] && continue
  if git merge-base --is-ancestor "$lab" "$branch" 2>/dev/null && [ "$(git rev-list --count "$branch..$lab")" = 0 ]; then
    only=$(git rev-list --count "$ref..$lab")   # commits the lab has that the base doesn't
    if [ "$only" -gt 0 ]; then
      echo "FAIL $branch contains lab branch $lab. Lab work never merges; take the finding, not the commits."
      fail=1
    fi
  fi
done

behind=$(git rev-list --count "$branch..$ref" 2>/dev/null || echo 0)
[ "$behind" -gt 30 ] && echo "WARN $branch is $behind commits behind the integration base $ref: merge it in before you build more."

[ $fail -eq 0 ] && echo "OK $branch"
exit $fail
