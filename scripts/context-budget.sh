#!/usr/bin/env bash
# Keeps agent-facing docs small enough to load. Run after any edit under docs/ or .claude/.
# 1. No markdown file in docs/ or .claude/ is over FAIL_KB (warns past WARN_KB).
# 2. Every `docs/...` path quoted in CLAUDE.md, .claude/ or ops/ exists.
set -uo pipefail
# .claude/worktrees/ holds local git worktrees (other branches, git-ignored); never scanned.
cd "$(dirname "$0")/.."
WARN_KB=${WARN_KB:-20}
FAIL_KB=${FAIL_KB:-40}
fail=0

# 1. Size budget. An agent's single read tops out near 25k tokens (~90 KB of prose);
#    40 KB leaves room for the rest of the session.
while IFS= read -r f; do
  kb=$(( $(wc -c <"$f") / 1024 ))
  if (( kb > FAIL_KB )); then echo "FAIL size: $f is ${kb} KB (limit ${FAIL_KB}). Split it by section."; fail=1
  elif (( kb > WARN_KB )); then echo "warn size: $f is ${kb} KB (aim under ${WARN_KB})."; fi
done < <(find docs .claude CLAUDE.md -path .claude/worktrees -prune -o -name '*.md' -print 2>/dev/null)

# 2. Quoted doc paths resolve.
while IFS= read -r path; do
  [[ -e "$path" ]] || { echo "FAIL ref: \`$path\` is quoted but does not exist"; fail=1; }
done < <(grep -rhoE --exclude-dir=worktrees '`docs/[^` ]+`' CLAUDE.md .claude ops 2>/dev/null | tr -d '`' | sort -u)

(( fail )) && exit 1
echo "context budget ok"
