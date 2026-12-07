#!/usr/bin/env bash
# Copy stream 2's synthetic students (profiles, named, hidden truth, cards) into data/real/students/ (git-ignored).
# Read-only on the other branch: git archive writes nothing there. Usage: pull_students.sh [ref]
set -euo pipefail
REF=${1:-origin/wbs/2.1-synthetic-profiles}
HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="$HERE/data/real/students"
rm -rf "$DEST" && mkdir -p "$DEST"
TOP="$(git -C "$HERE" rev-parse --show-toplevel)"
git -C "$TOP" archive "$REF" evals/students | tar -x -C "$DEST" --strip-components=2 $(tar --version | grep -q GNU && echo --wildcards) '*.yaml'
printf '{"ref": "%s", "commit": "%s"}\n' "$REF" "$(git -C "$HERE" rev-parse --short "$REF")" > "$DEST/SOURCE.json"
echo "pulled $(ls "$DEST/profiles" | wc -l) profiles, $(ls "$DEST/named" | wc -l) named, $(ls "$DEST/hidden" | wc -l) hidden from $REF"
