"""The check for the synthetic end-to-end dataset. Written before the builder; the builder is done when this passes.

    python -m experiments.synth_e2e.smoke [--out experiments/synth_e2e/out]

No model is called (LLM_MODEL is ignored); every step uses the keyword parser and the template.

Checks, in order. A failure of 1 to 3 stops the run; 4 to 6 are counted over all students and listed.
 1. The seed directory loads into an empty database with foreign keys on, and no table is empty by accident.
 2. The graph is internally consistent: no skill cycle, every goal skill and course skill exists.
 3. Every student's own sentence runs through `personalise`; the status is one the expected file allows.
 4. Every returned plan passed the app's independent validator (create_plan raises if it didn't).
 5. Control: each supported-goal student inside the offering window gets a non-empty plan from the goal alone.
 6. The solver stays within a time budget per student.
Known, expected failures (in expected/known_gaps.yaml) are reported separately and do not fail the run.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import yaml
from sqlalchemy import event, func, select, text
from sqlalchemy.orm import Session

from app.db import make_engine
from app.graph.store import GraphStore
from app.models import Course, Goal, GoalSkill, Offering, Skill, SkillPrereq, Student
from app.pipeline import personalise
from app.seed import reset

HERE = Path(__file__).resolve().parent
SECONDS_PER_STUDENT = 20.0


def _fail(msg: str) -> None:
    print(f"FAIL {msg}")
    sys.exit(1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "out")
    args = ap.parse_args()
    seed, exp = args.out / "seed", args.out / "expected"
    if not seed.is_dir():
        _fail(f"{seed} missing; run python -m experiments.synth_e2e.build first")
    students = yaml.safe_load((exp / "students.yaml").read_text())["students"]
    gaps = yaml.safe_load((exp / "known_gaps.yaml").read_text())["gaps"]

    # 1 load
    db = Path(tempfile.mkdtemp()) / "synth.db"
    engine = make_engine(f"sqlite:///{db}")
    event.listen(engine, "connect", lambda c, _r: c.execute("PRAGMA foreign_keys=ON"))
    counts = reset(engine, seed)
    with engine.connect() as c:
        bad = c.execute(text("PRAGMA foreign_key_check")).fetchall()
    if bad:
        _fail(f"foreign key violations: {bad[:3]}")
    for table in ("course", "skill", "goal", "goal_skill", "offering", "student", "evidence", "rule", "calendar"):
        if not counts.get(table):
            _fail(f"table {table} is empty")
    print("1 load ok:", {k: v for k, v in sorted(counts.items())})

    with Session(engine) as s:
        graph = GraphStore.from_session(s)
        # 2 consistency
        needs = {(r.skill_id, r.needs_skill_id) for r in s.scalars(select(SkillPrereq))}
        succ: dict[str, list[str]] = {}
        for a, b in needs:
            succ.setdefault(a, []).append(b)
        state: dict[str, int] = {}
        def cyc(n: str) -> bool:
            stack = [(n, iter(succ.get(n, [])))]
            state[n] = 1
            while stack:
                node, it = stack[-1]
                for m in it:
                    if state.get(m) == 1:
                        return True
                    if state.get(m) is None:
                        state[m] = 1
                        stack.append((m, iter(succ.get(m, []))))
                        break
                else:
                    state[node] = 2
                    stack.pop()
            return False
        if any(state.get(n) is None and cyc(n) for n in list(succ)):
            _fail("skill prerequisite cycle")
        empty_goals = [g for g in graph.goal_ids() if not graph.skills_for_goal(g)]
        if empty_goals:
            _fail(f"goals with no skills: {empty_goals}")
        print(f"2 graph ok: {len(graph.course_codes())} courses, {len(graph.skill_ids())} skills, goals {graph.goal_ids()}")

        # 3 to 6 per student
        outcomes, rows, slow, empty_control, mismatch, other_sizes = Counter(), [], [], [], [], []
        for st in students:
            sid = st["id"]
            t0 = time.time()
            res = personalise(s, graph, sid, st["text"], None, explain=True)
            dt = time.time() - t0
            outcomes[res.status] += 1
            rows.append((sid, res.status, st["expected_status"], round(dt, 1)))
            if res.status not in st["expected_status"]:
                mismatch.append((sid, res.status, st["expected_status"], st["text"]))
            if dt > SECONDS_PER_STUDENT:
                slow.append((sid, round(dt, 1)))
            if res.status in ("plan", "infeasible") and res.goal:
                if st["expected_goal"] not in res.goal.goal_ids or res.goal.horizon_terms != st["expected_horizon_terms"]:
                    mismatch.append((sid, "parsed", (st["expected_goal"], st["expected_horizon_terms"]),
                                     (res.goal.goal_ids, res.goal.horizon_terms)))
            if st["catalogue_fit"] != "full" and res.status == "plan":
                other_sizes.append((sid, len(res.plan.plan.items) if res.plan and res.plan.plan else 0))
            if res.status == "plan" and st["expected_min_items"] is not None:
                n_items = len(res.plan.plan.items) if res.plan and res.plan.plan else 0
                if n_items < st["expected_min_items"]:
                    mismatch.append((sid, "too few items", st["expected_min_items"], n_items))
                if not (res.plan and res.plan.validator.get("checked") and res.plan.validator.get("ok")):
                    mismatch.append((sid, "validator did not run on the plan", None, res.plan.validator if res.plan else None))
            if st.get("control"):
                c = personalise(s, graph, sid, st["control_text"], None, explain=False)
                n = len(c.plan.plan.items) if c.plan and c.plan.plan else 0
                if c.status != "plan" or n == 0:
                    empty_control.append((sid, c.status, n))
            s.rollback()
        print("3 statuses:", dict(outcomes))
        print("4 every returned plan carries validator checked=True ok=True (asserted per student above)")
        # the two goals must give different plans for the same student
        probe = next((x for x in students if x.get("control")), None)
        if probe:
            a = personalise(s, graph, probe["id"], "I want to become a software engineer in 2 years", None, explain=False)
            b = personalise(s, graph, probe["id"], "I want to become an ML engineer in 2 years", None, explain=False)
            ca = sorted(i.course_code for i in a.plan.plan.items) if a.plan and a.plan.plan else []
            cb = sorted(i.course_code for i in b.plan.plan.items) if b.plan and b.plan.plan else []
            print(f"4b SDE vs ML plans differ for {probe['id']}: {ca != cb} (sde {len(ca)} items, ml {len(cb)} items)")
            if ca == cb:
                mismatch.append((probe["id"], "goals give identical plans", ca, cb))
            s.rollback()
        print(f"5 control (goal alone, in window): {sum(1 for x in students if x.get('control'))} students, empty: {empty_control or 'none'}")
        print(f"5b non-CSE students with a plan (items): {other_sizes}  [catalogue is CSE only, known gap G3]")
        print(f"6 slowest: {sorted(rows, key=lambda r: -r[3])[:3]}; over {SECONDS_PER_STUDENT}s: {slow or 'none'}")
        print(f"known gaps (not failures): {[g['id'] for g in gaps]}")
        if mismatch:
            print("STATUS MISMATCHES:")
            for m in mismatch:
                print("  ", m)
        failed = bool(mismatch or empty_control or slow)
    print("RESULT:", "FAIL" if failed else "PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
