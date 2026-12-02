"""B-2d.7 tool-rounds experiment driver. Runs inside the api container (python /exp_evals/tool_rounds/driver.py > results.jsonl).

Each turn goes through POST /api/professor/turn. Per turn it reads the model door's log (llm.llm_calls) and the
tool log (p1_tool_calls) by id window, so every call the turn caused, background ones included, is counted in spend.
Hard stop: total spend >= STOP_USD. A chat-model call with no cost stops the run (cost unknown). Embedding calls carry
no cost in the log; they are priced at the list price of text-embedding-3-large and reported apart.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

API = "http://127.0.0.1:8000"
STOP_USD = 2.80
EMBED_USD_PER_TOKEN = 0.13 / 1_000_000  # text-embedding-3-large list price
CASES = Path("/exp_evals/behaviour/cases.jsonl")
CHAT_TABLES = ("p1_turns", "p1_memory", "p1_memory_log", "p1_memory_tombstones", "p1_proposals", "p1_threads",
               "p1_sessions", "p1_session_notes", "p1_tool_calls", "p1_vectors")
conn = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, row_factory=dict_row)


def out(obj):
    print(json.dumps(obj, default=str), flush=True)


def http(method, path, body=None, timeout=180):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"null")


def max_id(table):
    return conn.execute(f"SELECT coalesce(max(id), 0) AS m FROM {table}").fetchone()["m"]


def clean(sid):
    for t in CHAT_TABLES:
        conn.execute(f"DELETE FROM {t} WHERE student_id = %s", (sid,))


spent = {"chat": 0.0, "embed_est": 0.0}


def total():
    return spent["chat"] + spent["embed_est"]


def turn(kind, case, sid, text, tid=None, session=None, page=None):
    """One turn; returns (response, row). Raises SystemExit on budget or unknown cost."""
    l0, t0 = max_id("llm.llm_calls"), max_id("p1_tool_calls")
    ctid = f"tr-{case}-{int(time.time() * 1000) % 10**9}"
    body = {"student_id": sid, "text": text, "client_turn_id": ctid, "session_id": session or f"tr-{case}",
            "page": page or {"screen": "today"}, **({"thread_id": tid} if tid else {})}
    start = time.perf_counter()
    err = None
    try:
        r = http("POST", "/api/professor/turn", body)
    except Exception as e:  # keep going: a failed turn is data too
        r, err = {}, f"{type(e).__name__}: {e}"[:300]
    wall = time.perf_counter() - start
    time.sleep(1.5)  # let the turn's background jobs (memory scan) log their calls inside this window
    calls = conn.execute("SELECT id, call_type, ok, fake, cached, cost_usd, latency_ms, input_tokens, turn_id, error_kind "
                         "FROM llm.llm_calls WHERE id > %s ORDER BY id", (l0,)).fetchall()
    tools = conn.execute("SELECT name, args, ok, ms FROM p1_tool_calls WHERE id > %s ORDER BY id", (t0,)).fetchall()
    unpriced = [c for c in calls if c["cost_usd"] is None and not c["fake"] and not c["cached"] and c["ok"]
                and not c["call_type"].startswith("embed") and not c["call_type"].startswith("kb_")]
    chat_cost = sum(c["cost_usd"] or 0 for c in calls if not c["call_type"].startswith(("embed", "kb_")))
    embed_cost = sum((c["input_tokens"] or 0) * EMBED_USD_PER_TOKEN for c in calls
                     if c["call_type"].startswith(("embed", "kb_")))
    spent["chat"] += chat_cost
    spent["embed_est"] += embed_cost
    seen, repeats = set(), 0
    for t in tools:
        k = (t["name"], json.dumps(t["args"], sort_keys=True))
        repeats += k in seen
        seen.add(k)
    loop_calls = [c for c in calls if c["call_type"] == "turn" and c["turn_id"] == ctid]
    row = {"kind": kind, "case": case, "student": sid, "text": text, "error": err,
           "route": r.get("route"), "intent": r.get("intent"), "source": r.get("source"),
           "model_calls_turn": len(loop_calls),
           "model_calls_all": len(calls),
           "call_types": [c["call_type"] for c in calls],
           "tool_calls": len(tools), "tools": [t["name"] for t in tools],
           "tool_repeats": repeats, "tools_failed": sum(not t["ok"] for t in tools),
           "hit_cap": len(loop_calls) >= 10 or len(tools) >= 12,
           "wall_s": round(wall, 2), "cost_usd": round(chat_cost + embed_cost, 6),
           "spent_total": round(total(), 4), "reply": (r.get("text") or "")[:200]}
    out(row)
    if unpriced:
        out({"stop": "unpriced chat-model call", "calls": [c["id"] for c in unpriced]})
        raise SystemExit(3)
    if total() >= STOP_USD:
        out({"stop": f"budget reached: {total():.4f}"})
        raise SystemExit(2)
    return r, row


def behaviour():
    for line in CASES.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        sid = c.get("student", "S028")
        clean(sid)
        tid = None
        for i, m in enumerate(c["msgs"]):
            r, _ = turn("behaviour:" + c["group"].split(",")[0], f"{c['id']}.{i}", sid, m, tid,
                        session=f"tr-b-{c['id']}")
            tid = r.get("thread_id") or tid


def journey():
    for sid in ("S026", "S004", "S055"):
        clean(sid)
        today = http("GET", f"/api/students/{sid}/today")
        topic = ((today.get("step") or {}).get("topic_name") or (today.get("step") or {}).get("topic") or "recursion")
        tid = None
        for i, m in enumerate([f"explain {topic}", f"why is {topic} in my plan?", "give me a hint for this",
                               "how am i doing this week?", "what should I do next"]):
            r, _ = turn("journey", f"j-{sid}.{i}", sid, m, tid, session=f"tr-j-{sid}")
            tid = r.get("thread_id") or tid


def plan_change():
    seqs = [
        ["set my hours to 8"],
        ["i want fewer hours next week, maybe 6", "go ahead"],
        ["can you move machine learning earlier in my plan?"],
        ["drop my hardest course this semester"],
        ["swap my elective for something on data science", "yes"],
        ["i have exams in two weeks, cut my study load and focus on exam topics", "go ahead"],
        ["i already know recursion well, skip it", "ok"],
        ["undo the last change"],
        ["i want to take a minor in AI, am i eligible?"],
        ["i failed the last quiz, what changes now?"],
    ]
    for sid in ("S026", "S004"):
        for j, seq in enumerate(seqs):
            clean(sid)
            tid = None
            for i, m in enumerate(seq):
                r, _ = turn("plan_change", f"p-{sid}-{j}.{i}", sid, m, tid, session=f"tr-p-{sid}-{j}")
                tid = r.get("thread_id") or tid


if __name__ == "__main__":
    out({"start": time.strftime("%Y-%m-%dT%H:%M:%S"), "stop_usd": STOP_USD})
    try:
        http("POST", "/api/admin/reset", timeout=600)
        behaviour()
        journey()
        plan_change()
        out({"done": True, "spent_chat": spent["chat"], "spent_embed_est": spent["embed_est"]})
    except SystemExit as e:
        out({"done": False, "exit": e.code, "spent_chat": spent["chat"], "spent_embed_est": spent["embed_est"]})
        sys.exit(0)
