"""Eval V-behaviour: does the Professor do the right thing, not only pick the right box? Made-up student messages
from the tech lead's 2026-12-01 lab session: vague openers, impossible numbers, a goal named without asking to switch,
a record clash, a follow-up that says "that". Each case checks what happened: memory saved or not, which change was
proposed, whether the reply asks or names the right thing.

- code (default, model off): rows marked "code" must pass from rules and templates alone.
- live (--live, real model, spends): every row, each run --reps times (default 3), since the router can differ.
  Bar: every row passes on every run.

Each case starts from a clean chat for its student (turns, memories, proposals cleared); the engine data stays.

    PYTHONPATH=. python -m evals.behaviour
    PYTHONPATH=. python -m evals.behaviour --live --reps 3

Results: evals/out/behaviour.json (or behaviour_live.json).
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = Path(__file__).with_name("cases.jsonl")
CHAT_TABLES = ("p1_turns", "p1_memory", "p1_memory_log", "p1_memory_tombstones", "p1_proposals", "p1_threads",
               "p1_sessions", "p1_session_notes", "p1_tool_calls", "p1_vectors")


def clean(sid: str) -> None:
    from prototype.api import db

    with db.cursor() as cur:
        for t in CHAT_TABLES:
            cur.execute(f"DELETE FROM {t} WHERE student_id = %s", (sid,))


def judge(check: dict, r: dict) -> list[str]:
    """What went wrong for one reply, in words; empty when it passed."""
    why = []
    intent, text = r.get("intent"), r.get("text") or ""
    prop = r.get("proposal") or {}
    if "intent_in" in check and intent not in check["intent_in"]:
        why.append(f"intent {intent}, wanted {check['intent_in']}")
    if intent in check.get("intent_not", []):
        why.append(f"intent {intent} is wrong here")
    if check.get("not_template") and r.get("source") == "template":
        why.append("a fixed template answered")
    if check.get("no_memory") and r.get("memory_saved"):
        why.append(f"saved a memory: {r['memory_saved'].get('description')}")
    if check.get("memory") and not r.get("memory_saved"):
        why.append("no memory saved")
    if check.get("no_proposal") and prop:
        why.append(f"proposed {prop.get('kind')}")
    if "proposal_kind" in check and prop.get("kind") != check["proposal_kind"]:
        why.append(f"proposal {prop.get('kind')}, wanted {check['proposal_kind']}")
    if "reply_re" in check and not re.search(check["reply_re"], text):
        why.append(f"reply lacks /{check['reply_re']}/")
    if "reply_not_re" in check and re.search(check["reply_not_re"], text):
        why.append(f"reply has /{check['reply_not_re']}/")
    if check.get("cites_note") and not any(str(c).startswith("n_") for c in r.get("cites") or []):
        why.append("no note cited")
    return why


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    live = "--live" in argv
    reps = int(argv[argv.index("--reps") + 1]) if "--reps" in argv else (3 if live else 1)
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    from evals.conversation_db import setup

    cases = [json.loads(x) for x in CASES.read_text(encoding="utf-8").splitlines() if x.strip()]
    if not live:
        cases = [c for c in cases if c["tier"] == "code"]
    if only:
        cases = [c for c in cases if c["id"] in only]
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = []
    with setup(live) as client:
        if "--reset" in argv:
            client.post("/api/admin/reset")
        for c in cases:
            sid = c.get("student", "S028")
            for rep in range(reps):
                clean(sid)
                tid, r = None, {}
                for m in c["msgs"]:
                    body = {"student_id": sid, "text": m, "session_id": f"behaviour-{c['id']}-{rep}",
                            "page": {"screen": "today"}, **({"thread_id": tid} if tid else {})}
                    resp = client.post("/api/professor/turn", json=body)
                    resp.raise_for_status()
                    r = resp.json()
                    tid = r.get("thread_id") or tid
                why = judge(c["check"], r)
                rows.append({"id": c["id"], "rep": rep, "group": c["group"], "msgs": c["msgs"], "ok": not why,
                             "why": why, "intent": r.get("intent"), "source": r.get("source"),
                             "proposal": (r.get("proposal") or {}).get("kind"),
                             "memory": (r.get("memory_saved") or {}).get("description"), "reply": r.get("text")})
                print(f"{'PASS' if not why else 'FAIL'}  {c['id']}#{rep}  {c['msgs'][-1]!r} -> {r.get('intent')} "
                      f"({r.get('source')}) {'; '.join(why)}\n      {(r.get('text') or '')[:220]!r}", flush=True)
    n_ok = sum(x["ok"] for x in rows)
    passed = n_ok == len(rows)
    doc = {"started": started, "live": live, "reps": reps, "cases": rows, "right": f"{n_ok} of {len(rows)}",
           "bar": "every row passes on every run", "passed": passed}
    out = ROOT / "evals" / "out" / ("behaviour_live.json" if live else "behaviour.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"behaviour{' live' if live else ''}: {n_ok} of {len(rows)} right -> {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
