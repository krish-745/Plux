"""T020 round 1, slot A4: re-planning after an event (master plan §6.1), on the prototype's buddy and the real
4.2 CSE graph, with the prototype's own leaf-level simulator (experiments/prototype_1/real_run.py).

    .venv/bin/python -m experiments.t020.a4_replan [--seeds 0 1 2] [--weeks 6]

Arms (all share the prototype's trigger layer T1..T4, compose step and verifier):
  local_patch  A4-b: rule-triggered local patch; T2 remediation = the baseline prerequisite path.
  ra4kt        A4-d: the same, with RA4KT-style counterfactual remediation for T2 (the prototype default).
  full_replan  A4-a: every evidence event re-solves the semester plan (CP-SAT) before composing.
Not run: A4-c minimum-disruption solver and A4-e knowledge-space fringe (code first).
After the weeks, the two commands the PS names run on every arm: reject a recommended course, change the goal.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

from experiments.prototype_1_3 import kt_variants as V
from experiments.prototype_1_3 import realdata as R
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.full_run import DEFAULT_STUDENTS, _versions
from experiments.prototype_1_3.rules import REAL_RULES
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.real_run import make_world, run_student, score
from experiments.prototype_1_3.schemas import Calibration

OUT = Path(__file__).resolve().parent / "out"


class FullReplan(Buddy):
    def process_event(self, event):
        sid = event.student_id
        orig = Buddy._kept_macro
        Buddy._kept_macro = staticmethod(lambda old, _s=self, _sid=sid: _s._macro(_sid))
        try:
            return super().process_event(event)
        finally:
            Buddy._kept_macro = staticmethod(orig)


ARMS = {"local_patch": (Buddy, "baseline", 1), "ra4kt": (Buddy, "ra4kt", 2), "full_replan": (FullReplan, "baseline", 1)}


def placed(plan):
    return {c: int(s) for s, cs in plan.get("semesters", {}).items() for c in cs}


def churn(a, b):
    pa, pb = placed(a), placed(b)
    return len(set(pa) ^ set(pb)) + sum(1 for c in pa if c in pb and pa[c] != pb[c])


def run_arm(arm, sid, seed, weeks, kg, c2l, leaves, tmp):
    cls, method, _ = ARMS[arm]
    p, h = R.read_student(sid)
    prof = R.profile_dict(p, kg, c2l)
    truth = R.leaf_truth(h, c2l, leaves, seed)
    db = tmp / f"{arm}_{sid}_{seed}.sqlite"
    db.unlink(missing_ok=True)
    st = Store(kg, Calibration(), path=db)
    buddy = cls(st, method=method, rules=dict(REAL_RULES))
    st.reset_all([prof])
    t0 = time.perf_counter()
    log = run_student(buddy, sid, truth, weeks, seed, 0.1, 60.0)
    secs = time.perf_counter() - t0
    vs = _versions(st, sid)
    ev = [(a, b) for a, b in zip(vs, vs[1:])]
    sem_moves = [churn(a["plan"], b["plan"]) for a, b in ev]
    row = score(log)
    plan = st.latest_plan(sid)[1]
    planned = [c for cs in plan["semesters"].values() for c in cs]
    pick = next((c for c in planned if (kg.courses[c].elective_slot or "")), planned[0] if planned else None)
    honoured = None
    if pick:
        buddy.reject_course(sid, pick)
        after = st.latest_plan(sid)[1]
        honoured = pick not in {c for cs in after["semesters"].values() for c in cs}
    other = "GOAL_AI" if plan["goal_id"] != "GOAL_AI" else "GOAL_SDE"
    before_goal = st.latest_plan(sid)[1]
    buddy.change_goal(sid, other)
    goal_moved = churn(before_goal, st.latest_plan(sid)[1])
    rem = [tuple(sorted((k, tuple(v)) for k, v in x["plan"].get("remediation", {}).items())) for x in vs]
    return {"arm": arm, "sid": sid, "seed": seed, "versions": len(vs), "events": row["events"],
            "remediation_steps": sum(len(p) for r in rem for _, p in r), "remediation_digest": hash(tuple(rem)) % 10**8,
            "invalid_plans": row["invalid_plans"], "churn_per_event": sum(sem_moves) / max(1, len(ev)),
            "versions_with_semester_change": sum(m > 0 for m in sem_moves),
            "triggers": dict(log["triggers"]), "ms_per_event": 1000 * secs / max(1, row["events"]),
            "override_honoured": honoured, "goal_change_moves": goal_moved,
            "mae_after": row.get("mae_after"), "proven": row.get("proven"),
            "false_proven_0.8": row.get("false_proven_0.8"), "assessed": row["assessed_leaves"]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--weeks", type=int, default=6)
    ap.add_argument("--students", default=DEFAULT_STUDENTS)
    a = ap.parse_args(argv)
    kg, c2l = make_world()
    leaves = sorted(kg.micro)
    tmp = OUT / "a4_db"
    tmp.mkdir(parents=True, exist_ok=True)
    rows = []
    with V.installed(V.VARIANTS["V7_floor_decay"]):
        for seed in a.seeds:
            for sid in a.students.split(","):
                for arm in ARMS:
                    r = run_arm(arm, sid, seed, a.weeks, kg, c2l, leaves, tmp)
                    rows.append(r)
                    print(json.dumps(r))
    (OUT / "a4_detail.json").write_text(json.dumps(rows, indent=1))
    res = {"experiment": "A4", "stage": "adaptation", "baseline": "local_patch",
           "harness": "prototype_1 real_run (leaf truth), graph 4.2", "arms": {}}
    for arm, (_, _, cx) in ARMS.items():
        per = []
        for s in a.seeds:
            rs = [r for r in rows if r["arm"] == arm and r["seed"] == s]
            per.append(rs)
        res["arms"][arm] = {"complexity": cx, "metrics": {
            "churn": [round(statistics.mean(r["churn_per_event"] for r in rs), 4) for rs in per],
            "plan_valid": 1.0 if all(r["invalid_plans"] == 0 for rs in per for r in rs) else
            round(1 - sum(r["invalid_plans"] for rs in per for r in rs) / sum(r["versions"] for rs in per for r in rs), 4),
            "override_honoured": [statistics.mean(1.0 if r["override_honoured"] else 0.0 for r in rs) for rs in per]}}
    (OUT / "a4_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
