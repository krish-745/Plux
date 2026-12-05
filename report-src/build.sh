#!/usr/bin/env bash
# Build the end-term report: report-src/*.tex -> report/<team_code>_endterm_report.pdf
# Usage: TEAM_CODE=0000 report-src/build.sh
# Fails if main content is over 20 pages or the anonymity check fails.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"
code="${TEAM_CODE:-IIT_5709}"
max_pages="${MAX_PAGES:-20}"
out="$root/report"
build="$here/build"
mkdir -p "$out" "$build"

printf '\\newcommand{\\teamcode}{\\detokenize{%s}}\n' "$code" > "$here/teamcode.tex"

command -v tectonic >/dev/null || { echo "tectonic not found (scoop install tectonic)"; exit 1; }
tectonic --keep-logs --outdir "$build" "$here/main.tex"

pages="$(python -c "import pypdf,sys;print(sum(l.isdigit() for l in pypdf.PdfReader(sys.argv[1]).page_labels))" "$build/main.pdf")"
echo "main content pages: ${pages:-?} (limit $max_pages)"
[ -n "$pages" ] && [ "$pages" -le "$max_pages" ] || { echo "FAIL: main content over $max_pages pages"; exit 1; }

todos="$(grep -c '^FUNDA-TODO:' "$build/main.log" || true)"
echo "open TODOs in the PDF: $todos"
grep '^FUNDA-TODO:' "$build/main.log" | sed 's/^FUNDA-TODO:/  -/' || true
[ "${SUBMIT:-0}" = 1 ] && [ "$todos" != 0 ] && { echo "FAIL: SUBMIT=1 needs zero TODOs"; exit 1; }

cp "$build/main.pdf" "$out/${code}_endterm_report.pdf"
echo "wrote report/${code}_endterm_report.pdf"
python "$here/check_pdf.py" "$out/${code}_endterm_report.pdf" || { echo "FAIL: coverage or forbidden-term check"; exit 1; }
[ -f "$root/.anonymity-local" ] || echo "WARN: no .anonymity-local, so institute terms are not checked"

# Scoped anonymity check: member names (team.yaml) and private terms (.anonymity-local)
# must not appear in the report sources. Run scripts/anonymity-check.sh before the submission push too.
terms="$(grep -E '^\s+- name:' "$root/team.yaml" | sed -E 's/.*name:\s*//')"
[ -f "$root/.anonymity-local" ] && terms="$terms"$'\n'"$(grep -v '^#' "$root/.anonymity-local")"
leak=0
while IFS= read -r t; do
  [ -z "$t" ] && continue
  grep -rIil -F -e "$t" "$here" --exclude-dir=build >/dev/null && { echo "FAIL: a private term appears in report-src"; leak=1; }
done <<< "$terms"
[ "$leak" = 0 ] && echo "anonymity (report sources): ok" || exit 1
