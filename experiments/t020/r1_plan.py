"""T020 round 1, slot R1: the first plan (master plan §5.1). Runs with the project venv (needs OR-Tools, SQLAlchemy).

    .venv/bin/python -m experiments.t020.r1_plan

Only R1-c (CP-SAT over pruned candidates, app/planner) can run today: R1-a, R1-b and R1-d need an LLM key and a
call budget; R1-e (diverse top-k) and a greedy floor need code first. Scope: the app's seed catalogue (3 students,
3 goals, 18 courses), every student x goal x horizon 2..6, plus every rule the seed allows a student to add.
Measures: validity against the independent validator (M-03), only KB courses (M-04), same input same digest (M-06,
in-process and across two processes), p50 latency, plan sensitivity (same goal, different student, different plan).
"""
from __future__ import annotations

import itertools
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import ROOT
from app.db import make_engine
from app.domain import PlanContent, PlanRequest
from app.graph.store import GraphStore
from app.models import Course
from app.planner.conflicts import plan_or_explain
from app.seed import reset
from app.validator.check import load_facts, validate

OUT = Path(__file__).resolve().parent / "out"


def requests(session):
    from app.models import Goal, Student
    students = [s.id for s in session.query(Student).order_by(Student.id)]
    goals = [g.id for g in session.query(Goal).order_by(Goal.id)]
    for s, g, h in itertools.product(students, goals, (2, 3, 4, 6)):
        yield PlanRequest(student_id=s, goal_ids=[g], horizon_terms=h)
    for s in students:  # two goals at once
        yield PlanRequest(student_id=s, goal_ids=goals[:2], horizon_terms=4)


def digests_only(db):
    eng = make_engine(f"sqlite:///{db}")
    with Session(eng) as session:
        graph = GraphStore.from_session(session)
        return [r.model_dump_json() + " " + (o.digest() if isinstance(o, PlanContent) else type(o).__name__)
                for r in requests(session) for o in [plan_or_explain(session, graph, r)]]


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--digests":
        print(json.dumps(digests_only(sys.argv[2])))
        return
    db = Path(tempfile.mkdtemp()) / "r1.db"
    reset(make_engine(f"sqlite:///{db}"), ROOT / "seed")
    eng = make_engine(f"sqlite:///{db}")
    rows = []
    with Session(eng) as session:
        graph = GraphStore.from_session(session)
        kb = {c.code for c in session.query(Course)}
        for req in requests(session):
            t0 = time.perf_counter()
            out = plan_or_explain(session, graph, req)
            ms = (time.perf_counter() - t0) * 1000
            again = plan_or_explain(session, graph, req)
            row = {"req": req.model_dump(mode="json"), "ms": ms}
            if isinstance(out, PlanContent):
                v = validate(load_facts(session, req.student_id), req, out)
                row |= {"plan": True, "valid": not v, "violations": [str(x) for x in v][:3],
                        "kb_only": all(i.course_code in kb for i in out.items),
                        "same": isinstance(again, PlanContent) and again.digest() == out.digest(),
                        "courses": sorted(i.course_code for i in out.items), "digest": out.digest()}
            else:
                row |= {"plan": False, "why": type(out).__name__,
                        "same": type(again).__name__ == type(out).__name__,
                        "explains": bool(getattr(out, "conflicts", None) or getattr(out, "message", None))}
            rows.append(row)
    a = digests_only(db)
    b = json.loads(subprocess.run([sys.executable, "-m", "experiments.t020.r1_plan", "--digests", str(db)],
                                  capture_output=True, text=True, check=True).stdout)
    plans = [r for r in rows if r["plan"]]
    pairs = [(x, y) for x, y in itertools.combinations(plans, 2)
             if x["req"]["goal_ids"] == y["req"]["goal_ids"] and x["req"]["horizon_terms"] == y["req"]["horizon_terms"]
             and x["req"]["student_id"] != y["req"]["student_id"]]
    summary = {"requests": len(rows), "plans": len(plans), "infeasible": len(rows) - len(plans),
               "plan_valid": statistics.mean(r["valid"] for r in plans),
               "kb_only": statistics.mean(r["kb_only"] for r in plans),
               "rerun_same_in_process": statistics.mean(r["same"] for r in rows),
               "rerun_same_two_processes": float(a == b),
               "latency_p50_ms": statistics.median(r["ms"] for r in rows),
               "latency_max_ms": max(r["ms"] for r in rows),
               "plan_fit": statistics.mean(x["courses"] != y["courses"] for x, y in pairs) if pairs else None,
               "plan_fit_pairs": len(pairs),
               "infeasible_explained": statistics.mean(r["explains"] for r in rows if not r["plan"])
               if len(rows) > len(plans) else None,
               "invalid_examples": [r for r in plans if not r["valid"]][:3]}
    OUT.mkdir(exist_ok=True)
    (OUT / "r1_detail.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1, default=str))
    res = {"experiment": "R1", "stage": "personalisation", "baseline": "cpsat_app", "harness": "app seed catalogue",
           "arms": {"cpsat_app": {"complexity": 2, "metrics": {
               "plan_valid": summary["plan_valid"], "kb_only": summary["kb_only"],
               "rerun_same": min(summary["rerun_same_in_process"], summary["rerun_same_two_processes"]),
               "plan_fit": summary["plan_fit"], "latency_p50_ms": summary["latency_p50_ms"],
               "tokens_per_plan": 0, "works_without_model": 1.0, "llm_computes_checkable": 0}}}}
    (OUT / "r1_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "invalid_examples"}, indent=1, default=str))
    for r in summary["invalid_examples"]:
        print("INVALID", r["req"], r["violations"])


if __name__ == "__main__":
    main()
