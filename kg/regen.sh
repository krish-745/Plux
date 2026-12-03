#!/bin/sh
# Rebuild seed_data/ after new bank items or hints, and cut a release. Run from the repo root with Postgres up
# (docker start kb-db-1) and .env filled. The database kb_seed must already hold every graph.
# From nothing, with no preloaded database and all six graphs, use kg/regen_all.sh instead (T103).
set -e
set -a; . ./.env; set +a
export DATABASE_URL="host=127.0.0.1 port=5432 dbname=kb_seed user=kb password=kb" PYTHONPATH=kb/src
# the graphs that hold bank families under active work; add me or econ here when their families change
for g in cs founder design; do uv run -q --project kb python kg/build.py --graph $g --load --reset --export-seed; done
uv run -q --project kb python kg/regen_hints.py
uv run -q --project kb python kg/regen_vectors.py
git checkout -- seed_data/vectors/text-embedding-3-large@768/meta.json
uv run -q --project kb python -m bank.mocks.gate
uv run -q --project kb python kg/gates/g1_shape.py
uv run -q --project kb python kg/build.py --release
