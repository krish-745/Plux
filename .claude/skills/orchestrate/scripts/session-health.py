"""Context use per live Codex session: latest token_count event in each recent rollout file."""
import json, os, glob, time

LIMIT = 300_000  # model_auto_compact_token_limit in the cliproxy profile
now = time.time()
files = [f for f in glob.glob(os.path.expanduser("~/.codex/sessions/**/*.jsonl"), recursive=True)
         if now - os.path.getmtime(f) < 6 * 3600]
rows = []
for f in files:
    cwd = model = first = None
    last = None
    with open(f, errors="ignore") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except Exception:
                continue
            p = e.get("payload") or {}
            t = e.get("type")
            if t == "session_meta":
                cwd = p.get("cwd")
            if t == "turn_context":
                model = p.get("model") or model
            if t == "event_msg" and p.get("type") == "user_message" and first is None:
                first = (p.get("message") or "")[:60].replace("\n", " ")
            if t == "event_msg" and p.get("type") == "token_count" and p.get("info"):
                last = p["info"]
    if not last:
        continue
    ctx = (last.get("last_token_usage") or {}).get("input_tokens", 0)
    tot = (last.get("total_token_usage") or {}).get("total_tokens", 0)
    win = last.get("model_context_window")
    age = int((now - os.path.getmtime(f)) / 60)
    rows.append((age, model, cwd, ctx, tot, win, first))
rows.sort()
print(f"{'idle_min':>8} {'model':<12} {'ctx_now':>8} {'%300K':>6} {'total':>10} {'window':>8}  cwd | first prompt")
for age, model, cwd, ctx, tot, win, first in rows:
    print(f"{age:>8} {str(model):<12} {ctx:>8} {100*ctx/LIMIT:>5.0f}% {tot:>10} {str(win):>8}  {cwd} | {first}")
