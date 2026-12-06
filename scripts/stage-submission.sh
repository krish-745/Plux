#!/usr/bin/env bash
# Stage the end-term ZIP tree (guidelines section 2) in a new folder, from this working tree.
#   bash scripts/stage-submission.sh <dest> [team_code]
# prototype/ becomes self-contained: every folder the API Dockerfile copies from the repo root is copied
# under prototype/, compose.yaml becomes prototype/docker-compose.yml with the API built from context ".",
# and the Dockerfile and its .dockerignore lose their "prototype/" prefix. The repo's own files are not changed.
# Check the result with: cd <dest>/prototype && docker compose up   (no arguments)
set -euo pipefail
repo="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
dest="${1:?destination folder, e.g. ../submission}"
team="${2:-0000}"
[ -e "$dest" ] && { echo "destination exists: $dest (pick a new one)" >&2; exit 1; }
mkdir -p "$dest"; dest="$(cd -- "$dest" && pwd)"
case "$dest/" in "$repo/"*) echo "destination must be outside the repo" >&2; exit 1 ;; esac
P="$dest/prototype"

copy() {  # copy repo-relative path(s) $1 (may be a glob) to $2 (a folder), skipping caches and secrets
  local src
  for src in $repo/$1; do
    [ -e "$src" ] || { echo "missing: ${src#"$repo"/}" >&2; exit 1; }
    mkdir -p "$2"; cp -R "$src" "$2/"
  done
}

# 1. prototype/ itself (without dev output, dependencies and local secrets)
mkdir -p "$P"
(cd "$repo/prototype" && tar --exclude='__pycache__' --exclude='node_modules' --exclude='.next' --exclude='.env' \
   --exclude='brag-output' --exclude='compose.tracing.yaml' --exclude='compose.campus.example.yaml' -cf - .) | (cd "$P" && tar -xf -)

# 2. every repo-root source the API Dockerfile copies, at the same relative path under prototype/
grep -E '^COPY ' "$repo/prototype/api/Dockerfile" | while read -r _ rest; do
  set -- $rest; shift_dest="${!#}"
  for src in "${@:1:$#-1}"; do
    case "$src" in prototype/*|--*) continue ;; esac
    if [ "$src" = seed_data ]; then continue; fi  # prototype/seed_data is already the shipped seed (step 1)
    rel_dir="$(dirname -- "$src")"
    copy "$src" "$P/$rel_dir"
  done
done

# 3. build from prototype/ instead of the repo root
mv "$P/compose.yaml" "$P/docker-compose.yml"
sed -i -e 's#^\(\s*context:\) \.\.$#\1 .#' -e 's#^\(\s*dockerfile:\) prototype/api/Dockerfile$#\1 api/Dockerfile#' "$P/docker-compose.yml"
sed -i -e 's#^COPY prototype/#COPY #' "$P/api/Dockerfile"
sed -i -e 's#^!prototype/#!#' -e 's#^prototype/api/tests$#api/tests#' "$P/api/Dockerfile.dockerignore"
grep -q 'context: \.\.' "$P/docker-compose.yml" && { echo "compose still builds from .." >&2; exit 1; }
grep -q '^COPY prototype/' "$P/api/Dockerfile" && { echo "Dockerfile still copies prototype/" >&2; exit 1; }
find "$dest" -name '__pycache__' -type d -prune -exec rm -rf {} +
rm -rf "$P/kg/dq_report"  # report build files (LaTeX logs carry local paths); the data-quality PDF ships under data/
# a Windows checkout has CRLF text files; the images run Linux, where "sh script" fails on CRLF. Binary files are untouched.
python - "$dest" <<'PY'
import pathlib, sys
n = 0
for p in pathlib.Path(sys.argv[1]).rglob('*'):
    if p.is_file() and p.stat().st_size < 50_000_000:
        b = p.read_bytes()
        if b'\r\n' in b and b'\0' not in b[:8192]:
            p.write_bytes(b.replace(b'\r\n', b'\n')); n += 1
print(f'line endings: {n} text files converted to LF')
PY

# 4. data, design, report and demo at the paths the guidelines name
for f in knowledge_base schema.md sources.csv data_quality_report.pdf student_profiles.json survey_summary.pdf; do
  copy "data/$f" "$dest/data"
done
for f in "demo/${team}_demo.mp4" "product/${team}_ux_design.pdf" "report/${team}_endterm_report.pdf"; do
  if [ -e "$repo/$f" ]; then copy "$f" "$dest/$(dirname -- "$f")"; else echo "NOT YET: $f (add it before zipping)"; fi
done
echo "staged: $dest"
echo "next: cd \"$P\" && docker compose up    then zip with a password as ${team}_endterm_submission.zip"
