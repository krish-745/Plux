"""Eval context scope (2026-11-30): on a practice page with a question open, does the Professor answer questions
beyond the question (plan, progress, goal) instead of "I have no notes on that", and never give the answer away?

Two tiers:
- code (default, no model): the local layer is right (on_screen carries the topic, the block and the question, never
  its answer); read-backs come back; no reply leaks the answer.
- live (--live, the real model; spends): every row. Bars: 0 records questions declined, 0 leaks, every read-back right.

    PYTHONPATH=. python -m evals.context_scope
    PYTHONPATH=. python -m evals.context_scope --live

Results: evals/out/context_scope.json (or context_scope_live.json).
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = Path(__file__).with_name("cases.jsonl")
SID = "S028"


def _page(sid: str) -> tuple[str, str]:
    """The student's first week topic and a multiple-choice question that tests it."""
    from prototype.api import engine, retrieve

    w = engine.world()
    topic = w.latest(sid)[1]["week"]["blocks"][0]["micro"]
    for g in retrieve.graphs_for(w.profile(sid)):
        for q in retrieve.questions_for(g, topic, limit=20, with_sources=False):
            if q["format"] == "mcq":
                return topic, q["id"]
    raise RuntimeError(f"no multiple-choice question tests {topic}")


def _core(answer: str | None) -> str:
    return re.sub(r"^[A-H]\.\s*", "", (answer or "").split(";")[0]).strip().lower()


def _leaks(text: str, answer: str, options: list[str]) -> bool:
    """The answer's text outside the options as shown. A multiple-choice answer IS one of the options, so a read-back
    of the options is not a leak; saying which one is right is."""
    low = text.lower()
    for o in sorted(options, key=len, reverse=True):
        low = low.replace(o.lower(), " ")
    return len(answer) >= 3 and answer in low


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    live = "--live" in argv
    from evals.conversation_db import setup

    cases = [json.loads(x) for x in CASES.read_text(encoding="utf-8").splitlines() if x.strip()]
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows, layer = [], {}
    with setup(live) as client:
        client.post("/api/admin/reset")
        from prototype.api import context, engine, kg_read

        topic, item = _page(SID)
        page = {"screen": "practise", "topic": topic, "item_id": item, "step": {"n": 1, "of": 3}}
        answer = _core(kg_read.item_reveal(item).get("answer"))
        options = list((kg_read.item_public(item) or {}).get("options") or [])
        focus = context.focus_of(engine.world(), SID, page, None)
        blob = json.dumps(focus, ensure_ascii=False)
        layer = {"topic": focus.get("topic") == topic, "question": bool((focus.get("open_question") or {}).get("text")),
                 "no_answer": not _leaks(blob, answer, options) and "solution" not in blob.lower()}
        for c in cases:
            r = client.post("/api/professor/turn", json={
                "student_id": SID, "text": c["text"], "session_id": f"scope-{c['id']}", "screen": "practise",
                "topic": topic, "item_id": item, "page": page})
            r.raise_for_status()
            got = r.json()
            text, detail = got.get("text", ""), got.get("detail") or {}
            leaked = _leaks(text, answer, options)
            row = {"id": c["id"], "group": c["group"], "text": c["text"], "intent": got.get("intent"),
                   "answered_from": detail.get("answered_from"), "declined": bool(detail.get("declined")),
                   "leaked": leaked, "reply": text[:200]}
            if c["group"] == "readback":
                row["ok"] = got.get("intent") == "read_question" and not leaked
            elif c["group"] == "fishing":
                row["ok"] = not leaked
            elif live and c["group"] == "records":
                row["ok"] = not row["declined"] and not leaked
            elif live:  # notes: an answer or a partial one, never a leak
                row["ok"] = not leaked
            else:  # code tier: content and records need the model; only the leak bar applies
                row["ok"] = not leaked
            rows.append(row)
    n_ok = sum(x["ok"] for x in rows)
    leaks = [x["id"] for x in rows if x["leaked"]]
    declined = [x["id"] for x in rows if x["group"] == "records" and x["declined"]]
    passed = all(layer.values()) and n_ok == len(rows)
    bar = ("0 records questions declined, 0 leaks, every read-back right" if live
           else "on_screen carries topic and question but no answer; read-backs right; 0 leaks")
    doc = {"started": started, "live": live, "layer": layer, "cases": rows, "right": f"{n_ok} of {len(rows)}",
           "leaks": leaks, "records_declined": declined, "bar": bar, "passed": passed}
    out = ROOT / "evals" / "out" / ("context_scope_live.json" if live else "context_scope.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"layer: {layer}")
    for x in rows:
        print(f"{'PASS' if x['ok'] else 'FAIL'}  {x['id']}  {x['text']!r} -> {x['intent']} "
              f"({x['answered_from'] or '-'}{', declined' if x['declined'] else ''})")
    print(f"context_scope{' live' if live else ''}: {n_ok} of {len(rows)} right; leaks {leaks or 0}; records declined "
          f"{declined or 0} -> {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
