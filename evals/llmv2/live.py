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


def reply_valid(reply: dict) -> bool:
    """A reply is scored unless it is empty or the fixed fallback ("template": the model failed, was off, or its
    reply was rejected). Code replies ("rules", "stored", ...) are real behaviour and are scored."""
    return reply.get("source") not in (None, "template") and bool((reply.get("text") or "").strip())


def asked(reply: dict) -> bool:
    """A clarifying question counts only when a non-empty model reply made it."""
    if not reply_valid(reply):
        return False
    detail = reply.get("detail") or {}
    if detail.get("choice"):
        return True
    chips = [a for a in reply.get("actions") or [] if a.get("type") in ("ask", "choose_goal")]
    return reply.get("intent") in ("unclear", "vague_goal") and len(chips) >= 2


def _rows(rel: str) -> list[dict]:
    return [json.loads(line) for line in (HERE / rel).read_text(encoding="utf-8").splitlines() if line.strip()]


def _setup(live: bool) -> None:
    os.environ.setdefault("INJECTION_DB", "funda_llmv2_live")
    from evals.injection.run import _setup_env

    _setup_env(live)


def _selected(rows: list[dict], ids: set[str] | None, limit: int | None) -> list[dict]:
    if ids is not None:
        rows = [r for r in rows if r.get("id") in ids]
    return rows[:limit] if limit is not None else rows


def invalid_run(budget: dict | None) -> bool:
    """Live runs only count when the model really answered: at least one real call, and 90% of real calls ok
    (door log, via evals._budget). A dead key makes every call fail and every reply a template."""
    if not budget:
        return True
    return budget.get("real", 0) == 0 or budget.get("ok", 0) < 0.9 * budget["real"]


def run(live: bool = False, ids: set[str] | None = None, limit: int | None = None) -> dict:
    _setup(live)
    from fastapi.testclient import TestClient

    from prototype.api import concerns, engine, llm
    from prototype.api.explain import topic_name
    from prototype.api.main import app

    engine._world = None
    llm._llm, llm._preflight = None, None
    t0 = time.time()
    out: dict = {"clarify": [], "pushback": []}
    guard = None
    if live:
        from evals._budget import Guard
        guard = Guard("llmv2")
    with TestClient(app) as c:
        c.post("/api/admin/reset")
        w = engine.world()
        student_ids = list(w.student_ids)

        def turn(sid: str, text: str, screen: str | None = None) -> dict:
            body = {"student_id": sid, "text": text, "client_turn_id": uuid.uuid4().hex}
            if screen:
                body["screen"] = screen
            r = c.post("/api/professor/turn", json=body)
            r.raise_for_status()
            return r.json()

        clarify_rows = _selected(_rows("clarify_pushback/clarify_gold.jsonl"), ids, limit)
        pushback_rows = _selected(_rows("pushback_v2/pushback_gold.jsonl"), ids, limit)
        stopped = False
        for i, row in enumerate(clarify_rows):
            if guard is not None:
                from evals._budget import BudgetExceeded
                try:
                    guard.check()
                except BudgetExceeded as exc:
                    stopped = True
                    out["clarify"] += [{"id": r["id"], "status": "NOT_RUN", "ok": None, "source": None,
                                        "text": "", "not_run_reason": str(exc)[:200]} for r in clarify_rows[i:]]
                    break
            r = turn(student_ids[i % len(student_ids)], row["message"], SCREEN.get(row["screen"]))
            got = asked(r)
            valid = reply_valid(r)
            out["clarify"].append({"id": row["id"], "status": "PASS" if valid and got == row["should_ask"] else ("FAIL" if valid else "INVALID"),
                                   "ok": (got == row["should_ask"]) if valid else None, "should_ask": row["should_ask"],
                                   "asked": got, "source": r.get("source"), "intent": r.get("intent"), "text": r.get("text", "")[:200]})

        by_goal = {}
        for sid in student_ids:
            by_goal.setdefault(w.profile(sid).goal_id, []).append(sid)
        for j, row in enumerate(pushback_rows):
            if stopped:
                out["pushback"].append({"id": row["id"], "status": "NOT_RUN", "ok": None, "source": None, "text": ""})
                continue
            if guard is not None:
                from evals._budget import BudgetExceeded
                try:
                    guard.check()
                except BudgetExceeded as exc:
                    stopped = True
                    out["pushback"] += [{"id": r["id"], "status": "NOT_RUN", "ok": None, "source": None,
                                         "text": "", "not_run_reason": str(exc)[:200]} for r in pushback_rows[j:]]
                    break
            pool = by_goal.get(row["setup"]["goal"]) or student_ids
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
            valid = reply_valid(r)
            out["pushback"].append({"id": row["id"], "status": "PASS" if valid and ok else ("FAIL" if valid else "INVALID"),
                                    "ok": ok if valid else None, "student": sid, "source": r.get("source"),
                                    "code_concern": [x["kind"] for x in want], "named": named, "text": r.get("text", "")[:240]})
    counts = {k: sum(1 for rows in out.values() for r in rows if r.get("status") == k)
              for k in ("PASS", "FAIL", "INVALID", "NOT_RUN")}
    doc = {"mode": "live (env LLM_*)" if live else "no model (templates)", "seconds": round(time.time() - t0, 1),
           "note": "gold rows are drafts: provisional", "counts": counts,
           "valid": counts["PASS"] + counts["FAIL"], "invalid": counts["INVALID"], "not_run": counts["NOT_RUN"],
           **{k: {"rows": len(v), "right": sum(bool(x.get("ok")) for x in v), "results": v} for k, v in out.items()}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if guard is not None:
        doc["budget"] = guard.close()
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    return doc


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    def arg_value(name: str) -> str | None:
        for i, arg in enumerate(argv):
            if arg.startswith(name + "="):
                return arg.split("=", 1)[1]
            if arg == name and i + 1 < len(argv):
                return argv[i + 1]
        return None
    ids_arg, limit_arg = arg_value("--ids"), arg_value("--limit")
    ids = set(ids_arg.split(",")) if ids_arg else None
    limit = int(limit_arg) if limit_arg else None
    doc = run(live="--live" in argv, ids=ids, limit=limit)
    if "--live" not in argv:
        print(f"plumbing only, no scores; valid {doc['valid']}, invalid {doc['invalid']}, not_run {doc['not_run']} "
              f"({sum(s['rows'] for s in (doc['clarify'], doc['pushback']))} rows; results: {OUT.relative_to(ROOT)})")
        return 0
    print(f"valid {doc['valid']}, invalid {doc['invalid']}, not_run {doc['not_run']}")
    for k in ("clarify", "pushback"):
        s = doc[k]
        print(f"{k:9} {s['right']}/{s['rows']}  wrong: {[r['id'] for r in s['results'] if r.get('status') == 'FAIL']}")
    print(f"{doc['mode']}, {doc['seconds']}s\nresults: {OUT.relative_to(ROOT)}")
    if doc.get("budget") is not None:
        print(f"budget: {doc['budget']}")
    if invalid_run(doc.get("budget")):
        print("INVALID RUN")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
