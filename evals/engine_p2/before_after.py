"""Phase 4 of the tech-2 integration: the same simulated students, the same days and seed, once under the engine's own
belief (P1_BELIEF=p1) and once under prototype 2 (p2). Uses the time machine's simulator, whose students have a hidden
true ability per topic, so "wrongly proven" is measured, not guessed.

    python -m evals.engine_p2.before_after --students 20 --days 28 --seed 0

Runs on its own database (funda_eval_engine, created and loaded on first use), never on the dev data. Writes
evals/engine_p2/before_after.md and before_after.json. Simulated students only: a check on the engine, not a claim
about real ones.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
BASE = os.environ.get("P1_EVAL_DB_ADMIN", "postgresql://funda:funda@127.0.0.1:5433/funda")
EVAL_DB = os.environ.get("P1_EVAL_DB", "funda_eval_engine")


def _setup_db() -> str:
    import psycopg

    with psycopg.connect(BASE, autocommit=True) as c:
        if not c.execute("SELECT 1 FROM pg_database WHERE datname=%s", (EVAL_DB,)).fetchone():
            c.execute(f"CREATE DATABASE {EVAL_DB}")
    return BASE.rsplit("/", 1)[0] + "/" + EVAL_DB


def run(belief: str, students: int, days: int, seed: int) -> dict:
    os.environ["P1_BELIEF"] = belief
    os.environ["P1_DATA_DIR"] = tempfile.mkdtemp(prefix=f"engine_{belief}_")
    from prototype.api import db, engine, kg_read, mastery_p2, timemachine

    db.ensure_ready()
    kg_read.preload() if kg_read._ROWS is None else None
    if engine._world is not None:
        # close the previous World now: a dropped World's V7 install is undone whenever the GC collects it, which
        # would switch forgetting off in the middle of this run (see tests/test_p2_seam.py swap_back)
        engine._world._stack.close()
    engine._world, mastery_p2._bridge = None, None
    w = engine.world()
    w.reset()
    assert w.store._belief == belief
    timemachine._ensure()
    ids = timemachine._known_students(w)[:students]
    sc = timemachine.Scenario(f"ba_{belief}_{int(time.time())}", {"students": ids, "persona": "as_profile",
                                                                   "days": days, "seed": seed})
    t0 = time.time()
    timemachine._run(sc)
    if sc.state != "done":
        raise RuntimeError(f"{belief}: scenario {sc.state}: {sc.error}")
    rows = []
    for r in sc.result["students"]:
        c = r["checks"]
        rows.append({"student": r["student"], "persona": r["persona"], "answers": r["answers"],
                     "accuracy": r["accuracy"], "proven": r["diff"]["proven_after"],
                     "newly_proven": len(r["diff"]["newly_proven"]), "wrong_proven": c["false_proven"]["count"],
                     "wrong_topics": c["false_proven"]["topics"], "stuck": c["wheel_spin"]["count"],
                     "proven_planned_again": c["proven_planned_again"]["count"],
                     "reviews_due_end": (r["series"]["reviews_due"][-1]["value"] if r["series"]["reviews_due"] else 0),
                     "plan_changes": len(r["diff"]["plan_changes"])})
    for cid in list(sc.copies.values()):
        timemachine._drop(w, cid)
    return {"belief": belief, "seconds": round(time.time() - t0, 1), "students": rows}


def _sum(rows: list[dict], k: str) -> float:
    return sum((r[k] or 0) for r in rows)


def report(a: dict, b: dict, days: int, seed: int) -> str:
    A, B = {r["student"]: r for r in a["students"]}, {r["student"]: r for r in b["students"]}
    lines = [
        "# Engine before/after: the engine's own belief (p1) against prototype 2 (p2)",
        "",
        f"Simulated students from the time machine, {len(A)} students, {days} days, seed {seed}, persona as in each "
        "profile. Same students, same days, same random answers where the plans agree. Wrongly proven: proven while "
        "the student's hidden true ability is under 0.5. Simulated students only.",
        "",
        "| | p1 | p2 |",
        "| --- | --- | --- |",
    ]
    for k, name in [("proven", "topics proven at the end"), ("newly_proven", "newly proven in the run"),
                    ("wrong_proven", "wrongly proven"), ("stuck", "stuck topics"),
                    ("proven_planned_again", "proven topics planned again (not as review)"),
                    ("reviews_due_end", "reviews due on the last day"), ("plan_changes", "plan changes"),
                    ("answers", "answers")]:
        lines.append(f"| {name} | {_sum(a['students'], k):.0f} | {_sum(b['students'], k):.0f} |")
    wa, wb = _sum(a["students"], "wrong_proven"), _sum(b["students"], "wrong_proven")
    pa, pb = _sum(a["students"], "proven"), _sum(b["students"], "proven")
    lines.append(f"| wrongly proven, share of proven | {wa / pa:.0%} | {wb / pb:.0%} |" if pa and pb else "")
    lines.append(f"| seconds to run | {a['seconds']} | {b['seconds']} |")
    lines += ["", "## Per student", "",
              "| student | persona | proven p1 | proven p2 | wrong p1 | wrong p2 | stuck p1 | stuck p2 | due p1 | due p2 |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in sorted(A):
        x, y = A[s], B.get(s, {})
        lines.append(f"| {s} | {x['persona']} | {x['proven']} | {y.get('proven')} | {x['wrong_proven']} | "
                     f"{y.get('wrong_proven')} | {x['stuck']} | {y.get('stuck')} | {x['reviews_due_end']} | "
                     f"{y.get('reviews_due_end')} |")
    wrong = [(s, B[s]["wrong_topics"]) for s in sorted(B) if B[s]["wrong_topics"]]
    if wrong:
        lines += ["", "## Wrongly proven under p2", ""] + [f"- {s}: {', '.join(t)}" for s, t in wrong]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", type=int, default=20)
    ap.add_argument("--days", type=int, default=28)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--only", choices=["p1", "p2"], help="run one engine and print its totals (no report files)")
    args = ap.parse_args()
    os.environ["DATABASE_URL"] = _setup_db()
    os.environ.setdefault("LLM_MODEL", "")
    os.environ.setdefault("EMBEDDING_MODEL", "")
    os.environ["P1_JOBS_WORKER"] = "0"
    if args.only:
        r = run(args.only, args.students, args.days, args.seed)
        keys = ("proven", "wrong_proven", "stuck", "proven_planned_again", "answers")
        print(args.only, {k: _sum(r["students"], k) for k in keys}, os.environ.get("P2_CARD09"))
        return 0
    a = run("p1", args.students, args.days, args.seed)
    b = run("p2", args.students, args.days, args.seed)
    (HERE / "before_after.json").write_text(json.dumps({"p1": a, "p2": b}, indent=1))
    (HERE / "before_after.md").write_text(report(a, b, args.days, args.seed))
    print(report(a, b, args.days, args.seed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
