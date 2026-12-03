#!/usr/bin/env bash
# Start local Postgres and synchronise it with the latest published Entire KG bank branch.
# Set FUNDA_KG_REF to use a specific upstream branch or tag instead.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(git -C "$here" rev-parse --show-toplevel)"
name=funda-p2-db
port=5434
url="postgresql://funda:funda@127.0.0.1:$port/funda"
py="$root/.venv/bin/python"
cache="$root/experiments/kg/live"

case "${1:-}" in
  ""|--refresh|--reset) ;;
  *) echo "Usage: $0 [--refresh]" >&2; exit 2 ;;
esac

ref="${FUNDA_KG_REF:-}"
mkdir -p "$cache"
exec 9>"$cache/.sync.lock"
flock 9

if [ -z "$ref" ]; then
  discovered="$(git -C "$root" ls-remote --heads origin 'refs/heads/wbs/4.5-bank-v*')"
  ref="$(printf '%s\n' "$discovered" | awk '$2 ~ /^refs\/heads\/wbs\/4\.5-bank-v[0-9]+$/ {print $2}' | sort -V | tail -1)"
  [ -n "$ref" ] || { echo "No published KG bank branch found on Entire" >&2; exit 1; }
fi
sync_ref="refs/funda/prototype-2-kg"
git -C "$root" fetch --no-tags --no-write-fetch-head origin "+$ref:$sync_ref"
revision="$(git -C "$root" rev-parse "$sync_ref^{commit}")"
snapshot="$cache/$revision"
if [ ! -d "$snapshot" ]; then
  staging="$(mktemp -d "$cache/.staging.XXXXXX")"
  trap 'rm -rf -- "$staging"' EXIT
  git -C "$root" archive "$revision" kg kb/migrations seed_data/kg bank | tar -x -C "$staging"
  mv -T -- "$staging" "$snapshot"
  trap - EXIT
fi

if ! docker ps --format '{{.Names}}' | grep -qx "$name"; then
  if docker ps -a --format '{{.Names}}' | grep -qx "$name"; then
    docker start "$name" >/dev/null
  else
    docker run -d --name "$name" -p "127.0.0.1:$port:5432" -v "$name-data:/var/lib/postgresql/data" \
      -e POSTGRES_USER=funda -e POSTGRES_PASSWORD=funda -e POSTGRES_DB=funda pgvector/pgvector:pg16 >/dev/null
  fi
fi
for _ in $(seq 60); do
  docker exec "$name" pg_isready -U funda -d funda -q && break
  sleep 1
done
docker exec "$name" pg_isready -U funda -d funda -q
args=()
if [ -n "${1:-}" ]; then
  args+=(--refresh)
fi
(cd "$root" && "$py" -m experiments.prototype_2.refresh_kg "$url" "$snapshot" "$revision" "${args[@]}")
receipt="$(mktemp "$cache/.source.XXXXXX")"
printf '{"ref":"%s","commit":"%s"}\n' "$ref" "$revision" > "$receipt"
mv -- "$receipt" "$cache/SOURCE.json"
echo "export DATABASE_URL=$url"
