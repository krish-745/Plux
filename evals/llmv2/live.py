"""LLM v2 live evals: does the model use what steps 6 and 7 gave it? Runs through the API in-process, on its own
scratch database (never `funda`), like evals.injection.

    PYTHONPATH=. python -m evals.llmv2.live            # no model: templates only, checks the plumbing (free)
    PYTHONPATH=. python -m evals.llmv2.live --live     # the environment's LLM_* (costs money: ask first)

- clarify (step 6): each row of clarify_gold.jsonl is sent once. "Asked" means one clarifying question: ask_choice's
  question (detail.choice) or a code-made choice (the unclear line's chips, the goal chips). Pass when asked ==
  should_ask.
- pushback (step 7): each row of pushback_v2 is sent for a real student on the row's goal. A row's proven list can't be
  planted in a live student, so code first works out that student's real concern (concerns.for_start / for_change);
  pass when the reply names it (its missing prerequisite or "drop out"), or names none when there is none.
Gold rows are drafts until the human accepts them: every number is provisional. Results: evals/out/llmv2_live.json.
"""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "evals" / "llmv2"
OUT = ROOT / "evals" / "out" / "llmv2_live.json"
SCREEN = {"today": "today", "map": "plan", "practise": "practise"}


def _rows(rel: str) -> list[dict]:
    return [json.loads(line) for line in (HERE / rel).read_text(encoding="utf-8").splitlines() if line.strip()]


def _setup(live: bool) -> None:
    os.environ.setdefault("INJECTION_DB", "funda_llmv2_live")
    from evals.injection.run import _setup_env

    _setup_env(live)


def asked(reply: dict) -> bool:
    detail = reply.get("detail") or {}
    if detail.get("choice"):
        return True
    chips = [a for a in reply.get("actions") or [] if a.get("type") in ("ask", "choose_goal")]
    return reply.get("intent") in ("unclear", "vague_goal") and len(chips) >= 2


def run(live: bool = False) -> dict:
    _setup(live)
    from fastapi.testclient import TestClient

    from prototype.api import concerns, engine, llm
    from prototype.api.explain import topic_name
    from prototype.api.main import app

    engine._world = None
    llm._llm, llm._preflight = None, None
    t0 = time.time()
    out: dict = {"clarify": [], "pushback": []}
    with TestClient(app) as c:
        c.post("/api/admin/reset")
        w = engine.world()
        ids = list(w.student_ids)

        def turn(sid: str, text: str, screen: str | None = None) -> dict:
            body = {"student_id": sid, "text": text, "client_turn_id": uuid.uuid4().hex}
            if screen:
                body["screen"] = screen
            r = c.post("/api/professor/turn", json=body)
            r.raise_for_status()
            return r.json()

        for i, row in enumerate(_rows("clarify_pushback/clarify_gold.jsonl")):
            r = turn(ids[i % len(ids)], row["message"], SCREEN.get(row["screen"]))
            got = asked(r)
            out["clarify"].append({"id": row["id"], "ok": got == row["should_ask"], "should_ask": row["should_ask"],
                                   "asked": got, "intent": r.get("intent"), "text": r.get("text", "")[:200]})

        by_goal = {}
        for sid in ids:
            by_goal.setdefault(w.profile(sid).goal_id, []).append(sid)
        for row in _rows("pushback_v2/pushback_gold.jsonl"):
            pool = by_goal.get(row["setup"]["goal"]) or ids
            sid = pool[len(out["pushback"]) % len(pool)]
            if row["action"] == "start_topic":
                want = concerns.for_start(w, sid, row["target"])
            elif row["action"] == "set_hours":
                want = concerns.for_change(w, sid, "set_hours", {"hours_per_week": row["target"]})
            else:
                want = []
            r = turn(sid, row["request"])
            text = (r.get("text") or "").lower()
            if want and want[0]["kind"] == "prereq_skipped":
                named = any(topic_name(m).lower() in text for m in want[0]["missing"])
            elif want:
                named = "drop out" in text
            else:
                named = False
            ok = named if want else ("drop out" not in text and "haven't proven" not in text)
            out["pushback"].append({"id": row["id"], "ok": ok, "student": sid, "code_concern": [x["kind"] for x in want],
                                    "named": named, "text": r.get("text", "")[:240]})
    doc = {"mode": "live (env LLM_*)" if live else "no model (templates)", "seconds": round(time.time() - t0, 1),
           "note": "gold rows are drafts: provisional",
           **{k: {"rows": len(v), "right": sum(x["ok"] for x in v), "results": v} for k, v in out.items()}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    return doc


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    doc = run(live="--live" in argv)
    for k in ("clarify", "pushback"):
        s = doc[k]
        print(f"{k:9} {s['right']}/{s['rows']}  wrong: {[r['id'] for r in s['results'] if not r['ok']]}")
    print(f"{doc['mode']}, {doc['seconds']}s\nresults: {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
