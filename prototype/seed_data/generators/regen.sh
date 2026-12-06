#!/bin/sh
# Run from the repo root. --outputs-only rebuilds checked programme views without Postgres or an .env.
# The default also refreshes seed data after new bank items or hints and cuts a release. It expects .env
# and a running kb_seed database that already holds every graph.
set -e
case "$#" in
    0) ;;
    1) [ "$1" = --outputs-only ] || { echo "Usage: $0 [--outputs-only]" >&2; exit 2; } ;;
    *) echo "Usage: $0 [--outputs-only]" >&2; exit 2 ;;
esac

last_graph=
for program in kg/*/*/program.json; do
    [ -f "$program" ] || continue
    graph=${program#kg/}
    graph=${graph%%/*}
    [ "$graph" != "$last_graph" ] || continue
    uv run -q --project kb python kg/build.py --graph "$graph"
    last_graph=$graph
done
[ "$#" -eq 0 ] || exit 0

set -a; . ./.env; set +a
export DATABASE_URL="host=127.0.0.1 port=5432 dbname=kb_seed user=kb password=kb" PYTHONPATH=kb/src
# the graphs that hold bank families under active work; add me or econ here when their families change
for g in cs founder design upsc; do uv run -q --project kb python kg/build.py --graph $g --load --reset --export-seed; done
uv run -q --project kb python kg/regen_hints.py
uv run -q --project kb python kg/regen_vectors.py
git checkout -- seed_data/vectors/text-embedding-3-large@768/meta.json
uv run -q --project kb python -m bank.mocks.gate
uv run -q --project kb python kg/gates/g1_shape.py
uv run -q --project kb python kg/build.py --release
