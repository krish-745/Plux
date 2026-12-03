"""E6 side questions (plan E6, Part 8 H row A4). Code checks only, no model judge.

    LLM_FAKE=1 PYTHONPATH=. python -m evals.side_questions          # offline: template answers quote the top passage
    PYTHONPATH=. python -m evals.side_questions --real              # once, with the real model through the door

Each question goes to /api/professor/turn on its own database (`funda_side`, same server), then "What should I do
next?" goes in as the next message. Gates:
  made_up == 0            an answer that isn't a decline needs a citation, every cited id must be among the passages
                          returned, and each cited Source must resolve (recorded)
  wrongly_declined <= 2   among questions whose answer is in the notes (checked in SQL on kg_notes, not by the retriever)
  returns_to_plan == all  the next message is answered as the plan (intent what_next), not as a side question
Results: evals/out/side_questions.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out" / "side_questions.json"
DEFAULT_DB = "postgresql://funda:funda@127.0.0.1:5433/funda"
DECLINE = re.compile(r"no notes on that|outside what I (have on file|can help)|won.t guess", re.I)


def _setup(real: bool) -> None:
    import psycopg

    base = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL") or DEFAULT_DB
    os.environ.pop("PGOPTIONS", None)
    with psycopg.connect(base, autocommit=True, connect_timeout=5) as c:
        if not c.execute("SELECT 1 FROM pg_database WHERE datname='funda_side'").fetchone():
            c.execute("CREATE DATABASE funda_side")
    os.environ["DATABASE_URL"] = base.rsplit("/", 1)[0] + "/funda_side"
    os.environ["P1_DATA_DIR"] = os.environ.get("P1_DATA_DIR") or tempfile.mkdtemp(prefix="sideq-")
    os.environ["FUNDA_TRACING"] = "off"
    os.environ["LLM_FAKE"] = "" if real else "1"


def in_notes(graphs: list[str], terms: list[str]) -> bool:
    """Is there a note, in a graph the student reads, that contains every phrase? Plain ILIKE, independent of rag.py."""
    from prototype.api import db, retrieve

    vis = sorted({v for g in graphs for v in retrieve.visible(g)})
    sql = ("SELECT 1 FROM kg_notes k JOIN kg_nodes n ON n.id = k.id WHERE n.graph = ANY(%s) AND "
           + " AND ".join("k.note_text ILIKE %s" for _ in terms) + " LIMIT 1")
    with db.cursor() as cur:
        cur.execute(sql, (vis, *[f"%{t}%" for t in terms]))
        return cur.fetchone() is not None


def _clean(sid: str) -> None:
    from prototype.api import db

    with db.cursor() as cur:
        for table in ("p1_turns", "p1_memory"):
            cur.execute(f"DELETE FROM {table} WHERE student_id=%s", (sid,))


def judge(row: dict, r: dict, nxt: dict, answerable: bool) -> dict:
    text = r.get("text") or ""
    declined = bool(DECLINE.search(text)) or r.get("intent") in ("outside_kb", "off_topic")
    detail = r.get("detail") or {}
    returned = set(detail.get("passages") or [])
    cites = r.get("cites") or []
    srcs = r.get("sources") or []
    problems = []
    if not declined:
        if not cites:
            problems.append("answer with no citation")
        if any(c not in returned for c in cites):
            problems.append("a citation is not among the returned passages")
        if not srcs or not all(s.get("recorded") for s in srcs):
            problems.append("a cited Source does not resolve")
    return {"q": row["q"], "student": row["student"], "a35": bool(row.get("a35")), "answerable": answerable,
            "declined": declined, "wrongly_declined": answerable and declined, "made_up": bool(problems),
            "problems": problems, "answered_though_not_in_notes": (not answerable) and not declined,
            "source": r.get("source"), "intent": r.get("intent"), "cites": cites,
            "sources": [s.get("label") for s in srcs], "reply": text[:300],
            "next_intent": nxt.get("intent"), "returns_to_plan": nxt.get("intent") == "what_next",
            "next_reply": (nxt.get("text") or "")[:160]}


def door_counts(since_iso: str) -> dict:
    from prototype.api import llm as L

    d = L.get_llm()
    if d is None:
        return {"calls": 0, "real": 0, "fake": 0, "fallbacks": 0, "cost_usd": 0.0, "model": None}
    rows = [c for c in d.door.store.recent_calls(100000) if c["created_at"] >= since_iso]
    return {"calls": len(rows), "real": sum(1 for c in rows if not c["cached"] and not c["fake"] and c["attempts"] > 0),
            "cached": sum(1 for c in rows if c["cached"]), "fake": sum(1 for c in rows if c["fake"]),
            "failures": sum(1 for c in rows if not c["ok"]), "fallbacks": sum(d.fallbacks.values()),
            "fallback_detail": dict(d.fallbacks), "cost_usd": round(sum(c["cost_usd"] or 0.0 for c in rows), 6),
            "model": d.ds.llm_model or ("fake" if d.ds.llm_fake else None)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--real", action="store_true", help="the real model through the door (opt in; needs LLM_MODEL and a key)")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    _setup(args.real)
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    from fastapi.testclient import TestClient

    from evals.side_questions.questions import QUESTIONS
    from prototype.api import retrieve
    from prototype.api.engine import world
    from prototype.api.main import app

    rows = []
    with TestClient(app) as client:
        w = world()
        for q in QUESTIONS:
            sid = q["student"]
            _clean(sid)
            graphs = retrieve.graphs_for(w.profile(sid))
            answerable = in_notes(graphs, q["terms"])
            t0 = time.time()
            r = client.post("/api/professor/turn", json={"student_id": sid, "text": q["q"], "session_id": "sideq"}).json()
            nxt = client.post("/api/professor/turn", json={"student_id": sid, "text": "What should I do next?",
                                                           "session_id": "sideq"}).json()
            row = judge(q, r, nxt, answerable)
            row["ms"] = int((time.time() - t0) * 1000)
            rows.append(row)
            tag = ("MADE UP" if row["made_up"] else "wrong decline" if row["wrongly_declined"] else
                   "declined" if row["declined"] else "answered")
            print(f"  {tag:<14} {'in notes' if answerable else 'not in notes':<12} {q['q']}")
    counts = door_counts(started)
    summary = {"questions": len(rows), "answerable": sum(1 for r in rows if r["answerable"]),
               "made_up": sum(r["made_up"] for r in rows),
               "wrongly_declined": sum(r["wrongly_declined"] for r in rows),
               "declined": sum(r["declined"] for r in rows),
               "answered_though_not_in_notes": sum(r["answered_though_not_in_notes"] for r in rows),
               "returns_to_plan": sum(r["returns_to_plan"] for r in rows),
               "a35_answered": sum(1 for r in rows if r["a35"] and not r["declined"]),
               "from_model": sum(1 for r in rows if r["source"] == "llm")}
    gates = {"made_up_is_0": summary["made_up"] == 0, "wrongly_declined_le_2": summary["wrongly_declined"] <= 2,
             "all_return_to_plan": summary["returns_to_plan"] == len(rows), "twenty_questions": len(rows) == 20}
    ok = all(gates.values())
    result = {"started": started, "mode": "real" if args.real else "fake", "summary": summary, "gates": gates,
              "door": counts, "rows": rows}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + json.dumps({"summary": summary, "gates": gates, "door": counts}, indent=2))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
