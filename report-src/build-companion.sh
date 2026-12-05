#!/usr/bin/env bash
# Build the visual companion PDF (no page gate; anonymity scan still applies).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; root="$(dirname "$here")"
python "$here/facts/gen_retention.py" >/dev/null; python "$here/mk_companion.py" >/dev/null
tectonic --outdir "$here/build" "$here/companion.tex"
cp "$here/build/companion.pdf" "$root/report/IIT_5709_visual_companion.pdf"
terms="$(grep -E '^\s+- name:' "$root/team.yaml" | sed -E 's/.*name:\s*//')"
[ -f "$root/.anonymity-local" ] && terms="$terms"$'\n'"$(grep -v '^#' "$root/.anonymity-local")"
while IFS= read -r t; do [ -z "$t" ] && continue
  grep -rIil -F -e "$t" "$here/companion.tex" "$here/companion" >/dev/null && { echo "FAIL: private term"; exit 1; }; done <<< "$terms"
echo "wrote report/IIT_5709_visual_companion.pdf"
