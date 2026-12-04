#!/usr/bin/env bash
# OCR watcher for the "Moreeee Data" folder (KB_MORE_ROOT): new non-zip files get OCR'd and
# exported to ~/funda-kb-work/md/More Data/B.Tech/<DEPT>/<course>/<Type>/.
# Usage: kb/scripts/ocr-more.sh start   (background; survives closing the terminal)
#        kb/scripts/ocr-more.sh status  (add --watch to refresh every 15 s)
#        kb/scripts/ocr-more.sh stop
#        kb/scripts/ocr-more.sh plan    (what would be sent and the cost; sends nothing)
KB="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${KB_WORK_DIR:-$HOME/funda-kb-work}"
LOG="$WORK/ocr-more.log"
PROC="python -u -m kb ocr more --watch"
case "$1" in
  start)
    if pgrep -f "$PROC" >/dev/null; then echo "Already running. See: $0 status"; exit 0; fi
    mkdir -p "$WORK"
    cd "$KB" && PYTHONPATH=src nohup uv run python -u -m kb ocr more --watch >>"$LOG" 2>&1 &
    echo "Started. Log: $LOG"
    echo "Add keys to the key file as DATALABS_SECRET_KEYS=key1,key2 (or DATALABS_SECRET_KEY_2=...)."
    ;;
  stop)
    pkill -INT -f "$PROC" && echo "Stopping (finished pages are kept)." || echo "Not running."
    ;;
  status)
    OCR_LOG="$LOG" OCR_PROC="$PROC" "$KB/scripts/ocr-progress.sh" "$2"
    ;;
  plan)
    cd "$KB" && PYTHONPATH=src uv run python -m kb ocr more-plan 2>&1 | grep '^\[more\]'
    ;;
  *) sed -n 2,8p "$0"; exit 1 ;;
esac
