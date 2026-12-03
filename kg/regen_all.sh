#!/bin/sh
# One command from source to a checked release, with no preloaded database (T103).
#
#   sh kg/regen_all.sh [--dry-run]
#
# Run from the repo root with Postgres up (docker compose -f kb/compose.kb.yaml up -d db), .env filled (the embedding
# provider) and the extracted text under work/. It builds a scratch database, so it never touches kb or kb_seed.
#   REGEN_DB          scratch database name, default kb_regen. It is dropped and recreated. Refused when it is kb,
#                     kb_seed, postgres, a template, or starts with funda_, unless REGEN_ALLOW_NAME=1.
#   REGEN_DSN_BASE    default "host=127.0.0.1 port=5432 user=kb password=kb"
# Phases: 1 database, 2 load all six graphs (common first), 3 fresh export, 4 add what the seed lacks, 5 vectors,
# 6 gates, 7 release, 8 seed tests. Phase 4 never rewrites an existing seed row (kg/seed_append.py): a plain
# re-export is refused by the content guard in kg/load_pg.py because some packaged content (190 MCQ options in
# common/kg_answers.json) cannot be rebuilt from work/.
# It changes tracked files: seed_data/, kg/*/out/, the gate reports and a new kg/releases/bank_vN.json. Review with
# `git status` and commit what you want; nothing is committed or pushed here.
set -e
DRY=0; [ "$1" = "--dry-run" ] && DRY=1
DB="${REGEN_DB:-kb_regen}"
BASE="${REGEN_DSN_BASE:-host=127.0.0.1 port=5432 user=kb password=kb}"
case "$DB" in
  kb|kb_seed|postgres|template0|template1|funda_*) [ "$REGEN_ALLOW_NAME" = 1 ] || { echo "refusing database name $DB (set REGEN_ALLOW_NAME=1 to override)" >&2; exit 2; } ;;
esac
FRESH=kg/.regen_tmp
GRAPHS="common cs me econ founder design"   # SEED_ORDER in kg/build.py; cs, me and econ need common first
PY="uv run -q --project kb python"

step() { echo "== $1"; }
run() { if [ "$DRY" = 1 ]; then echo "   (dry run) $*"; else "$@"; fi; }
cleanup() { rm -rf "$FRESH"; }
trap cleanup EXIT

if [ "$DRY" = 0 ]; then set -a; . ./.env; set +a; fi
export PYTHONPATH=kb/src DATABASE_URL="$BASE dbname=$DB"

step "1/8 scratch database $DB"
run $PY -c "
import psycopg
with psycopg.connect('$BASE dbname=postgres', autocommit=True) as c:
    c.execute('DROP DATABASE IF EXISTS \"$DB\" WITH (FORCE)')
    c.execute('CREATE DATABASE \"$DB\"')
"

step "2/8 load graphs: $GRAPHS"
for g in $GRAPHS; do run $PY kg/build.py --graph "$g" --load --reset; done

step "3/8 fresh export with the content guard off (to $FRESH, not to seed_data)"
run rm -rf "$FRESH"
run $PY -c "
import sys, psycopg
from pathlib import Path
sys.path.insert(0, 'kg')
import load_pg
load_pg.seed_content_gaps = lambda *a, **k: []
with psycopg.connect('$BASE dbname=$DB') as c:
    print({g: sum(v.values()) for g, v in load_pg.export_seed(c, Path('$FRESH')).items()})
"

step "4/8 add the rows the seed lacks (existing rows keep their bytes)"
run $PY kg/seed_append.py "$FRESH" seed_data/kg

step "5/8 vectors for what is new (embedding provider through LiteLLM)"
META="seed_data/vectors/text-embedding-3-large@768/meta.json"
run cp "$META" "$FRESH.meta"
run $PY kg/regen_vectors.py
# regen_vectors rewrites made_by; keep the recorded provenance text and take only the new row count
run $PY -c "
import json
old = json.load(open('$FRESH.meta', encoding='utf-8')); new = json.load(open('$META', encoding='utf-8'))
old['rows'] = new['rows']
open('$META', 'w', encoding='utf-8', newline='\n').write(json.dumps(old, ensure_ascii=False, indent=2) + '\n')
"
run rm -f "$FRESH.meta"

step "6/8 gates"
run $PY -m bank.mocks.gate
run $PY kg/gates/g1_shape.py

step "7/8 release (written only when the bank sha changed)"
run $PY kg/build.py --release

step "8/8 seed tests"
run $PY -m pytest kb/tests/test_seed.py -q

echo "done. Review 'git status'; test_seed_round_trip fails on the base too (formatting of 321 old seed rows)."
