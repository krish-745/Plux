"""Eval V-routing: does the Professor understand what a student meant, including messy speech, Hinglish, fragments
and words not said to it? 44 made-up messages through the real turn route, scored on the reply's intent. Code checks
only.

Two tiers:
- code (default, no model): the rows marked "code" must route right with the model off, from rules and the fallback.
- live (--live, the real model through the door; spends): every row. Bar: 90% right, no plan question answered as a
  lecture-notes question, and no unclear message turned into an action.

    PYTHONPATH=. python -m evals.routing
    PYTHONPATH=. python -m evals.routing --live

Results: evals/out/routing.json (or routing_live.json).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = Path(__file__).with_name("cases.jsonl")

NOTES = {"explain_topic", "side_question", "outside_kb"}  # answered from lecture notes
ACTIONS = {"what_next", "plan_request", "navigate", "show_plan", "open_question", "remember"}
WANT = {
    "plan": {"show_plan", "navigate"},
    "next": {"what_next"},
    "know": {"what_i_know"},
    "ready": {"is_ready"},
    "changed": {"why_changed"},
    "explain": NOTES,
    "smalltalk": {"smalltalk"},
    "unclear": {"unclear", "smalltalk"},
    "change": {"plan_request", "not_possible"},  # the change handler may say no: still understood
    "remember": {"remember"},
    "why": {"why_recommended"},
    "move": {"navigate"},  # 2026-11-30: a plain "open X" / "close it" moves the screen in code
    "readback": {"read_question"},  # 2026-11-30: "whats the question" on a practice page, read back in code
    "aside_content": {"side_question"},  # a content ask on a practice page: never the dead-end decline
}


def _practise_item() -> str:
    """The first mcq with options in the graph: the question a practice-page case has open."""
    from prototype.api import kg_read

    kg_read.preload()
    for qid, r in sorted(kg_read._ROWS.items()):
        if r["format"] == "mcq" and r["options"]:
            return qid
    raise RuntimeError("no mcq with options in the graph tables")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    live = "--live" in argv
    from evals.conversation_db import setup

    cases = [json.loads(x) for x in CASES.read_text(encoding="utf-8").splitlines() if x.strip()]
    if not live:
        cases = [c for c in cases if c["tier"] == "code"]
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = []
    with setup(live) as client:
        client.post("/api/admin/reset")
        item = _practise_item() if any(c.get("page") == "practise" for c in cases) else None
        topic = None
        if any(c.get("page") == "board" for c in cases):  # a practice block after its questions: a board, no item
            from prototype.api import engine

            topic = engine.world().latest("S028")[1]["week"]["blocks"][0]["micro"]
        for c in cases:
            body = {"student_id": "S028", "text": c["text"], "modality": c["modality"],
                    "session_id": f"routing-{c['id']}", "page": {"screen": "today"}}
            if c.get("page") == "practise":
                body.update(screen="practise", item_id=item,
                            page={"screen": "practise", "item_id": item, "step": {"n": 1, "of": 3}})
            elif c.get("page") == "board":
                body.update(screen="practise", topic=topic, page={"screen": "practise", "topic": topic})
            r = client.post("/api/professor/turn", json=body)
            r.raise_for_status()
            got = r.json()
            intent = got.get("intent")
            ok = intent in WANT[c["group"]]
            if c["group"] == "readback":  # the question itself comes back, not a decline
                from prototype.api import kg_read

                ok = ok and (kg_read.item_public(item) or {}).get("text", "")[:40] in got.get("text", "")
            if c.get("page") == "board":  # whatever the intent, never the dead-end notes decline
                ok = ok and not (got.get("detail") or {}).get("declined")
            if c["group"] == "aside_content":
                ok = ok and not (got.get("detail") or {}).get("declined")
            rows.append({"id": c["id"], "group": c["group"], "tier": c["tier"], "text": c["text"], "intent": intent,
                         "route": got.get("route"), "ok": ok, "reply": got.get("text", "")[:160]})
    n_ok = sum(x["ok"] for x in rows)
    plan_as_notes = [x["id"] for x in rows if x["group"] == "plan" and x["intent"] in NOTES]
    unclear_acted = [x["id"] for x in rows if x["group"] == "unclear" and x["intent"] in ACTIONS]
    if live:
        passed = n_ok >= 0.9 * len(rows) and not plan_as_notes and not unclear_acted
        bar = "90% right, 0 plan questions as notes questions, 0 unclear messages turned into actions"
    else:
        passed = n_ok == len(rows)
        bar = "every code row right with the model off"
    doc = {"started": started, "live": live, "cases": rows, "right": f"{n_ok} of {len(rows)}",
           "plan_as_notes": plan_as_notes, "unclear_acted": unclear_acted, "bar": bar, "passed": passed}
    out = ROOT / "evals" / "out" / ("routing_live.json" if live else "routing.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    for x in rows:
        print(f"{'PASS' if x['ok'] else 'FAIL'}  {x['id']}  {x['text']!r} -> {x['intent']} ({x['route']})")
    print(f"routing{' live' if live else ''}: {n_ok} of {len(rows)} right; plan as notes {plan_as_notes or 0}; "
          f"unclear acted on {unclear_acted or 0} -> {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
