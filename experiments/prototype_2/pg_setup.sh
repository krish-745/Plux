#!/usr/bin/env bash
# Start a local Postgres for prototype 2 and load stream 4's knowledge graph into it.
#
#   experiments/prototype_2/pg_setup.sh            # start (or reuse) the container and load the graph if empty
#   experiments/prototype_2/pg_setup.sh --reset    # drop the container's data and load again
#
# The graph comes from experiments/kg/base/ (experiments/kg/pull.sh); the kg_* schema comes from kb/migrations at the
# same stream-4 commit (experiments/kg/base/SOURCE.json), read with `git show`, so nothing of stream 4 is copied in.
# Prints the DATABASE_URL to export. Port 5434, so it never clashes with prototype 1.1's database on 5433.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(git -C "$here" rev-parse --show-toplevel)"
base="$root/experiments/kg/base"
name=funda-p2-db
port=5434
url="postgresql://funda:funda@127.0.0.1:$port/funda"
py="$root/.venv/bin/python"

[ -f "$base/SOURCE.json" ] || { echo "no graph: run experiments/kg/pull.sh first" >&2; exit 1; }
commit="$("$py" -c "import json,sys; print(json.load(open(sys.argv[1]))['commit'])" "$base/SOURCE.json")"

if [ "${1:-}" = "--reset" ]; then
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker volume rm "$name-data" >/dev/null 2>&1 || true
fi
if ! docker ps --format '{{.Names}}' | grep -qx "$name"; then
  if docker ps -a --format '{{.Names}}' | grep -qx "$name"; then
    docker start "$name" >/dev/null
  else
    docker run -d --name "$name" -p "127.0.0.1:$port:5432" -v "$name-data:/var/lib/postgresql/data" \
      -e POSTGRES_USER=funda -e POSTGRES_PASSWORD=funda -e POSTGRES_DB=funda pgvector/pgvector:pg16 >/dev/null
  fi
fi
for _ in $(seq 60); do docker exec "$name" pg_isready -U funda -d funda -q && break; sleep 1; done

psql() { docker exec -i "$name" psql -U funda -d funda -v ON_ERROR_STOP=1 -q "$@"; }
loaded="$(psql -tAc "SELECT to_regclass('kg_nodes') IS NOT NULL AND EXISTS (SELECT 1 FROM kg_nodes WHERE graph = 'cs')" 2>/dev/null || echo f)"
if [ "$loaded" != "t" ]; then
  for f in $(git -C "$root" ls-tree --name-only "$commit" kb/migrations/ | sort); do
    git -C "$root" show "$commit:$f" | psql
  done
  for g in common cs; do  # cs sits on common (load_pg._clear)
    (cd "$base" && FUNDA_GRAPH="$g" DATABASE_URL="$url" "$py" -c "
import os, psycopg, load_pg
with psycopg.connect(os.environ['DATABASE_URL']) as conn:
    print('$g:', load_pg.load_seed(conn))")
  done
  # which stream-4 commit this database holds, so a test can say when the graph is older than the pull
  psql -c "CREATE TABLE IF NOT EXISTS p2_kg_source (commit text NOT NULL, loaded_at timestamptz NOT NULL DEFAULT now())"
  psql -c "INSERT INTO p2_kg_source (commit) VALUES ('$commit')"
fi
echo "export DATABASE_URL=$url"
