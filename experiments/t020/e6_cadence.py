"""E6: re-plan cadence. Arms: a = recompose every event (today), b = only when a trigger fires, c = once per session.

A session is the week's batch of answers (the simulator answers a whole week's items at once, event times 0.01 day apart).
Parameters fixed before the first run: students S028,S026,S013,N01,S004; 8 weeks; seeds 0,1,2; engine V7_floor_decay;
skip_p 0.1; forget half-life 60 days (full_run's defaults); goal target bar 0.70.

Per run: wall time, compose calls, plan versions, scores, the plan at every week start. "Same-state check": at each week
start, recompose what arm (a) would hold from the arm's own current state and compare with the plan the arm holds. This
isolates staleness from the drift of the answer stream (plans that differ change what is asked).

    python -m experiments.t020.e6_cadence [--weeks 8] [--seeds 0,1,2] [--students ...] [--jobs 4] [--out experiments/t020/out/e6]
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ARMS = {"a": "event", "b": "trigger", "c": "session"}
GOAL_BAR = 0.70


def run_one(job: dict) -> dict:
    from experiments.prototype_1 import kt_variants as V
    from experiments.prototype_1 import orchestrator as O
    from experiments.prototype_1 import realdata as R
    from experiments.prototype_1.event_store import Store
    from experiments.prototype_1.real_run import make_world, run_student, score
    from experiments.prototype_1.rules import REAL_RULES
    from experiments.prototype_1.schemas import Calibration

    sid, seed, weeks, arm = job["sid"], job["seed"], job["weeks"], job["arm"]
    kg, c2l = make_world()
    leaves = sorted(kg.micro)
    p, h = R.read_student(sid)
    prof = R.profile_dict(p, kg, c2l)
    truth = R.leaf_truth(h, c2l, leaves, seed)
    with V.installed(V.VARIANTS["V7_floor_decay"]):
        st = Store(kg, Calibration())
        buddy = O.Buddy(st, rules=dict(REAL_RULES), replan=ARMS[arm])
        st.reset_all([prof])
        stats = {"compose": 0, "last_now": None}
        orig_compose, orig_pe = buddy._compose, buddy.process_event

        def compose(*a, **k):
            stats["compose"] += 1
            return orig_compose(*a, **k)

        def pe(ev):
            stats["last_now"] = st.now_days
            return orig_pe(ev)

        buddy._compose, buddy.process_event = compose, pe
        weekplans, same = {}, {}

        def observer(w, plan):
            weekplans[w] = plan["week"]
            if w == 0:
                return
            held = buddy._pending.get(sid)
            now = st.now_days
            st.now_days = stats["last_now"]  # what (a) saw when it last composed
            try:
                rem = O._prune_remediation(held["rem"] if held else plan.get("remediation", {}), st.planning_states(sid))
                ref = orig_compose(sid, O.Buddy._kept_macro(plan), rem, plan.get("decisions", {}))
            finally:
                st.now_days = now
            same[w] = {"week_same": ref["week"] == plan["week"], "plan_same": ref == plan}
            if ref["week"] != plan["week"]:
                a = {b["micro"]: b for b in ref["week"]["blocks"]}
                b_ = {b["micro"]: b for b in plan["week"]["blocks"]}
                same[w]["topics_only_in_ref"] = len(set(a) - set(b_))
                same[w]["topics_only_in_arm"] = len(set(b_) - set(a))
                same[w]["blocks_changed"] = sum(1 for k in set(a) & set(b_) if a[k] != b_[k])
                same[w]["topics"] = len(a)

        t0 = time.time()
        log = run_student(buddy, sid, truth, weeks, seed, 0.1, 60.0, observer=observer)
        wall = time.time() - t0
        row = score(log)
        states, end = log["_states"], log["_truth"]
        goal = kg.goals[st.profile(sid).goal_id]
        tg = [m for m in goal.targets if m in end]
        row["goal_targets"] = len(tg)
        row["goal_true_ge_0.70"] = sum(1 for m in tg if end[m] >= GOAL_BAR)
        versions = st.db.execute("SELECT COUNT(*) FROM plan_versions WHERE student_id=?", (sid,)).fetchone()[0]
    return dict(job, wall_s=round(wall, 2), wall_per_week_s=round(wall / weeks, 3), compose_calls=stats["compose"],
                versions=versions, row=row, weekplans=weekplans, same_state=same, triggers=dict(log["triggers"]))


def git(*a, cwd=None):
    return subprocess.run(["git", *a], capture_output=True, text=True, cwd=cwd).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", default="S028,S026,S013,N01,S004")
    ap.add_argument("--weeks", type=int, default=8)
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--arms", default="a,b,c")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", default="experiments/t020/out/e6")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [dict(sid=s, seed=int(sd), weeks=a.weeks, arm=arm)
            for sd in a.seeds.split(",") for s in a.students.split(",") for arm in a.arms.split(",")]
    jobs.sort(key=lambda j: j["arm"] != "a")  # slowest first
    t0 = time.time()
    res = []
    with ProcessPoolExecutor(a.jobs) as ex:
        for r in ex.map(run_one, jobs):
            res.append(r)
            print(r["arm"], r["sid"], r["seed"], r["wall_s"], r["versions"], r["row"], flush=True)
            (out / "runs.json").write_text(json.dumps(dict(
                provenance=dict(graph=json.load(open("experiments/kg/base/SOURCE.json")).get("commit"),
                                harness=git("rev-parse", "--short", "HEAD", cwd="../harness"),
                                branch_base="8f5b5c0", params=dict(engine="V7_floor_decay", skip_p=0.1, forget_h=60.0, goal_bar=GOAL_BAR, weeks=a.weeks)),
                total_wall_s=round(time.time() - t0), runs=res), indent=1))


if __name__ == "__main__":
    main()
