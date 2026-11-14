#!/usr/bin/env bash
# Build the submission history fresh (docs/anonymity.md, "Build the submission repo fresh"; T003).
# Makes ONE new commit, authored and committed as the team alias, from the tree of <source-ref>,
# on a new orphan branch. It never rewrites an existing branch, so nobody's work moves.
#
# Usage: scripts/submission-snapshot.sh <source-ref> <new-branch>
#   e.g. scripts/submission-snapshot.sh origin/main submission
#
# This fixes HISTORY only. The tree is copied as is, so it still holds internal files
# (docs/anonymity.md, team.yaml, ops/, .claude/, .entire/) that must not ship. What to strip,
# and whether the hand-in is a pushed branch, a fresh repo or a zip, is the PS leads' call (T003).
# A PASS from scripts/anonymity-check.sh does not cover those files: it skips team.yaml and
# docs/anonymity.md, and its term checks only run when .anonymity-local exists.
# If this repo itself is shared, every other branch and the archive/* and backup/* tags still
# carry Co-Authored-By trailers: ship only the new branch, never --all, --mirror or --tags.
set -euo pipefail
src="${1:?source ref, e.g. origin/main}"
dst="${2:?new branch name, e.g. submission}"
cd "$(git rev-parse --show-toplevel)"
NAME="IIT_5709"; MAIL="iit5709.interiittech15.0@gmail.com"

git rev-parse --verify --quiet "$src^{commit}" >/dev/null || { echo "no such ref: $src" >&2; exit 1; }
if git rev-parse --verify --quiet "refs/heads/$dst" >/dev/null; then
  echo "branch $dst already exists; pick a new name or delete it first" >&2; exit 1
fi

tree=$(git rev-parse "$src^{tree}")
commit=$(GIT_AUTHOR_NAME="$NAME" GIT_AUTHOR_EMAIL="$MAIL" \
         GIT_COMMITTER_NAME="$NAME" GIT_COMMITTER_EMAIL="$MAIL" \
         git -c commit.gpgsign=false commit-tree "$tree" -m "Submission snapshot")
git branch "$dst" "$commit"
echo "created $dst at $commit (tree of $src, one unsigned commit as $NAME)"
echo "next: git switch $dst && bash scripts/anonymity-check.sh"
