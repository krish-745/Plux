#!/usr/bin/env sh
# Point prototype tracing at the lab's Langfuse (experiments/funda-lab-infra) and gather the model settings into
# prototype/.env, the file compose reads. Never prints a value. Dev only (D015); prototype/.env is git-ignored.
#   sh prototype/link-langfuse.sh [path/to/lab/.env]     default: ../../funda-lab-infra/.env
# Sets LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY (the lab's LANGFUSE_INIT_PROJECT_* keys), and copies
# any LLM_* value that is blank in prototype/.env but set in experiments/prototype-v1/.env.
set -eu
cd "$(dirname "$0")"
LAB="${1:-../../funda-lab-infra/.env}"
OUT=.env
[ -f "$LAB" ] || { echo "No lab .env at $LAB. Put the lab stack's .env there (chmod 600) or pass its path."; exit 1; }
[ -f "$OUT" ] || { cp .env.example "$OUT"; chmod 600 "$OUT"; }

get() { # get FILE KEY -> value (first match), empty if missing
  awk -v k="$2" 'index($0, k "=") == 1 { print substr($0, length(k) + 2); exit }' "$1"
}
put() { # put KEY VALUE: replace the line in prototype/.env or append it; the value goes through a temp file only
  tmp=$(mktemp)
  awk -v k="$1" -v v="$2" 'BEGIN { done = 0 }
    index($0, k "=") == 1 { print k "=" v; done = 1; next } { print }
    END { if (!done) print k "=" v }' "$OUT" > "$tmp"
  cat "$tmp" > "$OUT"; rm -f "$tmp"
}

pk=$(get "$LAB" LANGFUSE_INIT_PROJECT_PUBLIC_KEY)
sk=$(get "$LAB" LANGFUSE_INIT_PROJECT_SECRET_KEY)
port=$(get "$LAB" LANGFUSE_WEB_PORT)
[ -n "$pk" ] && [ -n "$sk" ] || { echo "The lab .env has no LANGFUSE_INIT_PROJECT_PUBLIC_KEY/SECRET_KEY."; exit 1; }
put LANGFUSE_PUBLIC_KEY "$pk"
put LANGFUSE_SECRET_KEY "$sk"
put LANGFUSE_HOST "http://host.docker.internal:${port:-3100}"
echo "Langfuse: keys linked, host http://host.docker.internal:${port:-3100} (from inside the api container)."

if [ -f ../.env ]; then
  for k in LLM_MODEL LLM_API_KEY LLM_API_BASE EMBEDDING_MODEL LLM_REASONING_EFFORT; do
    have=$(get "$OUT" "$k"); there=$(get ../.env "$k")
    if [ -z "$have" ] && [ -n "$there" ]; then put "$k" "$there"; echo "Model: copied $k from ../.env"; fi
  done
fi
chmod 600 "$OUT"
echo "Done. Start with: sh up.sh trace"
