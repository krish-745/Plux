#!/bin/bash
# Launch one Codex lane under Herdr.
# Usage: TASK_DIR=/tmp/<task> COORD=$HC_TERMINAL_ID WT=<worktree> launch.sh <LANE> [gpt-6-luna|gpt-6.2-sol] [effort]
# Expects $TASK_DIR/PACKET.md and $TASK_DIR/lanes/<LANE>.md. Report goes to $TASK_DIR/reports/<LANE>.md.
# SUFFIX=-r2 relaunches under a new name (names must be unique among live and finished terminals).
set -u
LANE="$1"; MODEL="${2:-gpt-6-luna}"; if [ "$MODEL" = gpt-6-luna ]; then DEF_EFFORT=high; else DEF_EFFORT=medium; fi; EFFORT="${3:-$DEF_EFFORT}"  # product lead, 3 Dec: Luna high, Sol medium
TASK_DIR="${TASK_DIR:?set TASK_DIR}"; COORD="${COORD:-$HC_TERMINAL_ID}"; WT="${WT:-$TASK_DIR/wt}"
CODEX="$(command -v codex)"
HERE="$(cd "$(dirname "$0")" && pwd)"
NAME="$(echo "$LANE" | tr 'A-Z' 'a-z' | cut -c1-28)${SUFFIX:-}"
if [ "$MODEL" = gpt-6-luna ]; then COMPACT=210000; else COMPACT=380000; fi
mkdir -p "$TASK_DIR/reports"
PROMPT="You are lane $LANE. Read $TASK_DIR/PACKET.md (rules + context), then $TASK_DIR/lanes/$LANE.md, and do it fully. Write your report to $TASK_DIR/reports/$LANE.md with your native file tool, then run: hc send $COORD \"$LANE done: $TASK_DIR/reports/$LANE.md\""
if [ "$MODEL" = gpt-6-luna ]; then
  PROMPT="$PROMPT
This is a Luna burst: about 10 minutes. Read only the files and refs your lane file names (plus what they directly cite); skip 'entire brain brief' and repo-wide exploration. Answer in at most 600 words or the table your lane file asks for. If the question turns out to need more than about 8 files, stop, write what you have plus the list of files still needed, and report."
else
  PROMPT="$PROMPT
This is a Sol packet: one medium step (roughly 10-25 minutes). Do the step it names, end with its test or receipt, report, then wait: the coordinator may send you the next packet in this same session. For reading you need (one question, a few files), you may launch up to ${LUNA_BURSTS:-2} Luna bursts at once with: TASK_DIR=$TASK_DIR COORD=\$HC_TERMINAL_ID bash $HERE/launch.sh <BURST-NAME> (write its lane file to $TASK_DIR/lanes/<BURST-NAME>.md first; name it after yourself, e.g. ${LANE}-b1)."
fi
exec hc run --bg --outlive-parent --name "$NAME" --label task="$(basename "$TASK_DIR")" --label lane="$LANE" \
  --cwd "$WT" -- "$CODEX" --no-daemon --profile cliproxy --search -m "$MODEL" \
  -c model_reasoning_effort="$EFFORT" -c model_auto_compact_token_limit=$COMPACT "$PROMPT"
