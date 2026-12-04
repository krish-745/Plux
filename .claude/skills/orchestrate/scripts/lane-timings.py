"""Reflect input: every Codex lane's start, wall minutes, peak context and compactions, from ~/.codex/sessions.

Usage: python3 lane-timings.py [YYYY/MM/DD ...]   (default: today and yesterday, UTC folders)
Flags each row against the tier targets in SKILL.md: Luna burst <= 12 min and peak < 150K with 0 compactions;
Sol packet <= 20 min. Lanes are recognised by the launch prompt "You are lane <NAME>".
"""
import datetime as dt
import glob
import json
import os
import re
import sys

root = os.path.expanduser("~/.codex/sessions")
days = sys.argv[1:] or [(dt.datetime.utcnow() - dt.timedelta(days=d)).strftime("%Y/%m/%d") for d in (1, 0)]
rows = []
for day in days:
    for f in glob.glob(f"{root}/{day}/*.jsonl"):
        first = last = lane = model = cwd = None
        peak = compactions = 0
        with open(f, errors="ignore") as fh:
            for line in fh:
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                ts = o.get("timestamp")
                if ts:
                    first = first or ts
                    last = ts
                p = o.get("payload") or {}
                if not isinstance(p, dict):
                    continue
                if o.get("type") == "session_meta":
                    cwd = p.get("cwd")
                if o.get("type") == "turn_context":
                    model = p.get("model") or model
                if not lane:
                    m = re.search(r"You are lane ([A-Za-z0-9][A-Za-z0-9-]+)", json.dumps(p)[:4000])
                    if m:
                        lane = m.group(1)
                if p.get("type") == "token_count":
                    u = ((p.get("info") or {}).get("last_token_usage") or {}).get("input_tokens") or 0
                    peak = max(peak, u)
                if o.get("type") == "compacted" or p.get("type") == "context_compacted":
                    compactions += 1
        if lane and first:
            t0 = dt.datetime.fromisoformat(first.replace("Z", "+00:00"))
            t1 = dt.datetime.fromisoformat(last.replace("Z", "+00:00"))
            rows.append((t0, lane, model or "?", round((t1 - t0).total_seconds() / 60), peak, compactions, cwd))

rows.sort()
print("start UTC | lane | model | min | peak ctx | compactions | flag | cwd")
for t0, lane, model, mins, peak, comp, cwd in rows:
    luna = "luna" in model
    flag = []
    if luna and mins > 12:
        flag.append("LONG-LUNA")
    if luna and (peak > 150_000 or comp):
        flag.append("FAT-LUNA")
    if not luna and mins > 20:
        flag.append("LONG-SOL")
    print(f"{t0:%m-%d %H:%M} | {lane} | {model} | {mins} | {peak} | {comp} | {','.join(flag) or 'ok'} | {cwd}")
