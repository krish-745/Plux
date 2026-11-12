#!/usr/bin/env bash
# Show OCR progress: alive or not, pages done, speed, time left, failures, pause state.
# Usage: kb/scripts/ocr-progress.sh          (once)
#        kb/scripts/ocr-progress.sh --watch  (refresh every 15 s; Ctrl-C to stop watching)
# OCR_LOG and OCR_PROC pick another run (ocr-more.sh sets them for the More Data watcher).
WORK="${KB_WORK_DIR:-$HOME/funda-kb-work}"
LOG="${OCR_LOG:-$WORK/ocr-run.log}"
PROC="${OCR_PROC:-python -u -m kb ocr chandra}"
KEYS="${KB_DATALAB_KEY_FILE:-$HOME/.config/funda/datalab.env}"

show() {
  python3 - "$WORK" "$LOG" "$PROC" "$KEYS" <<'EOF'
import glob, hashlib, os, re, subprocess, sys, time
work, log, proc, keyfile = sys.argv[1:5]
alive = subprocess.run(["pgrep", "-f", proc], capture_output=True).stdout.strip()
lines = open(log, errors="replace").read().splitlines() if os.path.exists(log) else []
totals = [int(m.group(1)) for l in lines if (m := re.search(r"jobs \((\d+) pages\)", l))]
total = totals[-1] if totals else None
prog = [l for l in lines if l.startswith("[ocr] chandra ")]
done = int(re.search(r"chandra (\d+)/", prog[-1]).group(1)) if prog else 0
cents = float(re.search(r"cents ([\d.]+)", prog[-1]).group(1)) if prog else 0.0
# speed from page files written in the last 10 minutes (or since the run started, if sooner)
now = time.time()
born = os.stat(log).st_birthtime if os.path.exists(log) and hasattr(os.stat(log), "st_birthtime") else now - 600
window = max(min(600, now - born), 60)
recent = sum(1 for f in glob.glob(f"{work}/ocr/*/*.json") if now - os.path.getmtime(f) < window)
rate = recent / (window / 60)
failed = sum(1 for _ in open(f"{work}/ocr/_failed.jsonl")) if os.path.exists(f"{work}/ocr/_failed.jsonl") else 0
paused = any("Paused" in l for l in lines[-3:])
# keys: counted from hashes, never printed
keys = []
if os.path.exists(keyfile):
    for l in open(keyfile):
        n, _, v = l.strip().partition("=")
        if re.match(r"^(export )?(DATALABS_SECRET_KEY|DATALAB_API_KEY|CHANDRA_API_KEY)S?(_\d+)?$", n.strip()):
            keys += [k.strip().strip('"').strip("'") for k in v.strip().strip('"').strip("'").split(",") if k.strip()]
keys = list(dict.fromkeys(keys))
sp = f"{work}/ocr/_spent_keys"
spent = set(open(sp).read().split()) if os.path.exists(sp) else set()
left = sum(1 for k in keys if hashlib.sha256(k.encode()).hexdigest() not in spent)
print(f"Status   : {'RUNNING' if alive else 'NOT RUNNING'}{'  (PAUSED: waiting for a new key)' if paused else ''}")
if total:
    pct = 100 * done / total
    bar = "#" * int(pct / 2.5) + "-" * (40 - int(pct / 2.5))
    print(f"Progress : [{bar}] {pct:5.1f}%   {done:,} / {total:,} pages")
    if rate and alive and not paused:
        print(f"Speed    : {rate:.0f} pages/min   about {(total - done) / rate / 60:.1f} h left")
print(f"Spent    : {cents / 100:.2f} USD this run")
print(f"Keys     : {left} unspent of {len(keys)} in the key file")
print(f"Failed   : {failed} job(s)" + (f"  (see {work}/ocr/_failed.jsonl)" if failed else ""))
print(f"Last log : {lines[-1] if lines else '(no log yet)'}")
EOF
}

if [ "$1" = "--watch" ]; then
  while true; do clear; date; show; sleep 15; done
else
  show
fi
