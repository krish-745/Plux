#!/usr/bin/env bash
# Start the demo API natively (no Docker) with every flag the demo needs.
# Run from the repo root:  scripts/demo/start-api.sh
# Any variable below can be overridden by the caller, e.g.  PORT=8099 scripts/demo/start-api.sh
# The flag list follows the api service in prototype/compose.yaml; Docker-only values (db:5432, TTS_URL, VOICE_URL,
# P1_DATA_DIR=/data) are left out. P1_SEMESTER_PLANNER is deliberately not set.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

# The LLM key and model live in prototype/.env. Load them without echoing anything.
if [ -f prototype/.env ]; then
  set -a
  # shellcheck disable=SC1091
  . prototype/.env >/dev/null 2>&1
  set +a
else
  echo "prototype/.env not found: Plux will answer with stand-in lines (no model key)." >&2
fi

# Postgres (native). The caller can point it elsewhere.
export DATABASE_URL="${DATABASE_URL:-postgresql://funda:funda@127.0.0.1:5433/funda_demo}"

# Routes the new web app needs (off by default in config._flag).
export FUNDA_STUDIO="${FUNDA_STUDIO:-1}"
export P1_TODOS="${P1_TODOS:-1}"
export FUNDA_NOTE_UPLOADS="${FUNDA_NOTE_UPLOADS:-1}"
export P1_DAILY_CHALLENGE="${P1_DAILY_CHALLENGE:-1}"   # /deck answers 403 without it
export FUNDA_BOARD_RUNTIME="${FUNDA_BOARD_RUNTIME:-1}" # the Board's live routes 404 without it

# The demo clock and the two weeks of history. As in compose.yaml, an empty FUNDA_DEMO_DATE means the machine's date.
export FUNDA_DEMO_DATE="${FUNDA_DEMO_DATE-2026-10-21}"
export DEMO_HISTORY="${DEMO_HISTORY-1}"

# Plux and the planner.
export PLUX_AGENT_TOOLS="${PLUX_AGENT_TOOLS:-1}"
export PLUX_CUTOVER="${PLUX_CUTOVER:-1}"
export PLUX_LANES_L="${PLUX_LANES_L:-0}"
export CLAIM_CHECK="${CLAIM_CHECK:-1}"
export P1_WEEK_PLANNER="${P1_WEEK_PLANNER:-p1_3}"

# Live-turn timing for the hackathon check.
export ROUND_START_CUTOFF_S="${ROUND_START_CUTOFF_S:-20}"
export TURN_DEADLINE_S="${TURN_DEADLINE_S:-30}"

# Model calls and retrieval, as in compose.yaml.
export RETRIEVAL="${RETRIEVAL:-kb}"
export GENERATE_QUESTION="${GENERATE_QUESTION:-off}"
export RERANK="${RERANK:-off}"
export EMBED_TIMEOUT_MS="${EMBED_TIMEOUT_MS:-2500}"
export MEMORY_RETRIEVAL="${MEMORY_RETRIEVAL:-hybrid}"
export MEMORY_SIM_FLOOR="${MEMORY_SIM_FLOOR:-0.35}"
export MEMORY_DUP_COS="${MEMORY_DUP_COS:-0.65}"
export MEMORY_WAIT_MS="${MEMORY_WAIT_MS:-150}"
export LLM_TIMEOUT_S="${LLM_TIMEOUT_S:-20}"
export LLM_MAX_TOKENS="${LLM_MAX_TOKENS:-700}"
export LLM_REASONING_EFFORT="${LLM_REASONING_EFFORT:-low}"
export LLM_STORE="${LLM_STORE:-postgres}"
export LLM_CACHE="${LLM_CACHE:-1}"
export LLM_DAILY_CAP="${LLM_DAILY_CAP:-500}"
export LLM_MAX_RETRIES="${LLM_MAX_RETRIES:-2}"
export LLM_EFFORT_BY_CALL="${LLM_EFFORT_BY_CALL:-turn=low,side_question=low,reply=low,explain=low,hint=low,route=low,guard=low,rerank=low,onboard_fill=low,memory_extract=low,chat_summarize=low,admin_digest=low,course_draft=low,course_map=low,preflight=low}"
export EMBED_PARTS_ON_START="${EMBED_PARTS_ON_START:-0}"
export OPENROUTER_DATA_COLLECTION="${OPENROUTER_DATA_COLLECTION:-deny}"
export FUNDA_TRACING="${FUNDA_TRACING:-off}"

# No outbound calls besides the model (PS section 5).
export LITELLM_LOCAL_MODEL_COST_MAP="${LITELLM_LOCAL_MODEL_COST_MAP:-True}"
export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}"
export TRANSFORMERS_OFFLINE="${TRANSFORMERS_OFFLINE:-1}"

# One line with the names of the flags that are on. Names only, never values.
on=()
for name in FUNDA_STUDIO P1_TODOS FUNDA_NOTE_UPLOADS P1_DAILY_CHALLENGE FUNDA_BOARD_RUNTIME DEMO_HISTORY \
            PLUX_AGENT_TOOLS PLUX_CUTOVER PLUX_LANES_L CLAIM_CHECK; do
  case "${!name:-}" in 1|on|true|yes) on+=("$name") ;; esac
done
[ -n "${LLM_API_KEY:-}" ] && on+=("LLM_API_KEY(set)")
[ -n "${FUNDA_DEMO_DATE:-}" ] && on+=("FUNDA_DEMO_DATE")
[ -n "${P1_WEEK_PLANNER:-}" ] && on+=("P1_WEEK_PLANNER")
echo "start-api: on: ${on[*]} | port ${PORT:-8003}"

exec "${UVICORN:-uvicorn}" prototype.api.main:app --host 127.0.0.1 --port "${PORT:-8003}"
