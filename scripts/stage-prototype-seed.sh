#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
dest_root="${1:-$repo_root}"
mkdir -p -- "$dest_root"
dest_root="$(cd -- "$dest_root" && pwd)"

seed_source="$repo_root/seed_data"
seed_target="$dest_root/prototype/seed_data"
generator_sources=(
  kg/build.py
  kg/regen.sh
  kg/regen_hints.py
  kg/regen_vectors.py
  kg/release.py
  kg/load_pg.py
  kb/src/kb/vectors.py
  kb/src/kb/eval/embed_bakeoff.py
)

if [[ ! -d "$seed_source" ]]; then
  printf 'missing source directory: %s\n' "$seed_source" >&2
  exit 1
fi
for relative in "${generator_sources[@]}"; do
  if [[ ! -f "$repo_root/$relative" ]]; then
    printf 'missing source file: %s\n' "$repo_root/$relative" >&2
    exit 1
  fi
done

# Capture the seed file list before copying so a destination inside the source
# cannot cause newly staged files to be picked up during this run.
mapfile -d '' seed_files < <(find "$seed_source" -type f ! -name '.env' ! -name '*.gz' -print0)
seed_abs="$(cd -- "$seed_source" && pwd)"
case "$dest_root/" in
  "$seed_abs/"*)
    printf 'destination must not be inside seed_data: %s\n' "$dest_root" >&2
    exit 1
    ;;
esac

mkdir -p -- "$seed_target"
copied=0
for source in "${seed_files[@]}"; do
  relative="${source#"$seed_source"/}"
  target="$seed_target/$relative"
  mkdir -p -- "$(dirname -- "$target")"
  cp -p -- "$source" "$target"
  printf 'copied %s -> %s\n' "$source" "$target"
  ((copied += 1))
done

for relative in "${generator_sources[@]}"; do
  target="$seed_target/generators/$(basename -- "$relative")"
  mkdir -p -- "$(dirname -- "$target")"
  cp -p -- "$repo_root/$relative" "$target"
  printf 'copied %s -> %s\n' "$repo_root/$relative" "$target"
  ((copied += 1))
done

if [[ -f "$seed_source/README.md" ]]; then
  cp -p -- "$seed_source/README.md" "$seed_target/README.md"
  printf 'copied %s -> %s\n' "$seed_source/README.md" "$seed_target/README.md"
  ((copied += 1))
fi

printf 'Total files copied: %d (seed files exclude .env and .gz files)\n' "$copied"
