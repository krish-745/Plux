#!/usr/bin/env bash
# Copy stream 4's knowledge graph (kg/) into experiments/kg/base/, untouched.
# Usage: experiments/kg/pull.sh [ref]   (default origin/wbs/4.1-knowledge-graphs)
# Layout is kept as upstream has it: base/cs/{cse,aids,common}, base/me/, base/build.py ... (kglib.GRAPHS = base/cs).
set -euo pipefail
ref="${1:-origin/wbs/4.1-knowledge-graphs}"
here="$(cd "$(dirname "$0")" && pwd)"
cd "$(git -C "$here" rev-parse --show-toplevel)"
git fetch -q origin 2>/dev/null || echo "warn: fetch failed, using local refs" >&2
sha="$(git rev-parse --short "$ref")"
rm -rf "$here/base" && mkdir -p "$here/base"
git archive "$ref" kg | tar -x -C "$here/base" --strip-components=1
printf '{"ref": "%s", "commit": "%s", "pulled_at": "%s"}\n' \
  "$ref" "$sha" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$here/base/SOURCE.json"
echo "pulled kg/ from $ref ($sha) into experiments/kg/base/"
