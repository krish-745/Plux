"""E7: which guessed numbers matter. One constant moved at a time (x0.5, x1.5), others fixed; plus Part 2 truth-forgetting mismatch.

Runs the prototype's closed loop (as full_run does, without the two commands) on 3 students x 3 seeds, 6 weeks.
Defaults are never edited: each task patches module constants inside its own process.
Usage: python -m experiments.t020.e7_sensitivity [--jobs 4] [--only NAME] --out experiments/t020/out/e7/raw.jsonl
"""
from __future__ import annotations

import argparse, dataclasses, json, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

STUDENTS = ["S028", "S026", "N01"]
SEEDS = [0, 1, 2]
WEEKS = 4  # cut from 6: one 6-week run takes ~250 s alone; see REPORT
SKIP_P, FORGET_H = 0.1, 60.0  # full_run defaults

# name -> (where, attribute, baseline value). Values below are the patched ones: {"x0.5": v, "x1.5": v}
SWEEP = {
    "ACADEMIC_SHARE": ("rules", "academic_share", 0.60, 0.30, 0.90),
    "MINUTES_PER_MARK": ("realdata", "MINUTES_PER_MARK", 1.8, 0.9, 2.7),
    "GATE_P": ("kt_engine", "GATE_P", 0.85, 0.425, 0.99),  # x1.5 = 1.275 is unreachable; capped at 0.99
    "V7_HALF_LIFE": ("v7", "half_life_days", 60.0, 30.0, 90.0),
    "V7_FLOOR": ("v7", "floor", 0.30, 0.15, 0.45),
    "T2_STREAK": ("triggers", "STRUGGLE_STREAK", 2, 1, 3),
    # T2_Y not swept: the simulator answers 0 or 100, so y_eff is 0 or ~1 and any Y in (0,1) behaves the same
    "T2_P": ("triggers", "STRUGGLE_P", 0.60, 0.30, 0.90),
}
# Part 2: truth forgetting differs from V7's own (60 / 0.30). name -> (forget_h, truth floor)
TRUTH = {"TRUTH_HL30": (30.0, 0.30), "TRUTH_HL120": (120.0, 0.30), "TRUTH_FLOOR0.2": (60.0, 0.20), "TRUTH_FLOOR0.4": (60.0, 0.40)}


def configs():
    out = [("BASE", {})]
    for n, (_, _, _, lo, hi) in SWEEP.items():
        out += [(f"{n}@x0.5", {n: lo}), (f"{n}@x1.5", {n: hi})]
    for n, (h, f) in TRUTH.items():
        out.append((n, {"_truth": (h, f)}))
    return out


def task(cfg_name, patch, sid, seed, weeks):
    from experiments.prototype_1 import kt_engine, kt_variants as V, normalizer, realdata, triggers, real_run as RR
    from experiments.prototype_1.event_store import Store
    from experiments.prototype_1.orchestrator import Buddy
    from experiments.prototype_1.rules import REAL_RULES
    from experiments.prototype_1.schemas import Calibration
    mods = dict(kt_engine=kt_engine, realdata=realdata, triggers=triggers, normalizer=normalizer)
    rules, v7 = dict(REAL_RULES), V.VARIANTS["V7_floor_decay"]
    forget_h = FORGET_H
    for k, val in patch.items():
        if k == "_truth":
            forget_h, RR.TRUTH_FLOOR = val
            continue
        where, attr, *_ = SWEEP[k]
        if where == "rules": rules[attr] = val
        elif where == "v7": v7 = dataclasses.replace(v7, **{attr: val})
        else: setattr(mods[where], attr, val)
    t0 = time.time()
    kg, c2l = RR.make_world()
    leaves = sorted(kg.micro)
    p, h = realdata.read_student(sid)
    prof = realdata.profile_dict(p, kg, c2l)
    truth = realdata.leaf_truth(h, c2l, leaves, seed)
    with V.installed(v7):
        st = Store(kg, Calibration())  # in memory
        buddy = Buddy(st, rules=rules)
        st.reset_all([prof])
        log = RR.run_student(buddy, sid, truth, weeks, seed, SKIP_P, forget_h)
        row = RR.score(log)
        versions = st.db.execute("SELECT COUNT(*) FROM plan_versions WHERE student_id=?", (sid,)).fetchone()[0]
        goal = kg.goals[st.latest_plan(sid)[1]["goal_id"]]
        end = log["_truth"]
        tg = [k for k in goal.targets if k in end]
        pr = [k for k, v in log["_states"].items() if v.assessments_taken > 0 and v.proficiency_demonstrated]
        row["false_proven_0.7"] = sum(1 for k in pr if end[k] < 0.70)
        row["goal_targets"] = len(tg)
        row["goal_true_ge_0.7"] = sum(1 for k in tg if end[k] >= 0.70)
    row.update(cfg=cfg_name, sid=sid, seed=seed, versions=versions, secs=round(time.time() - t0, 1))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default=None, help="comma-separated config names")
    ap.add_argument("--seeds", default=",".join(map(str, SEEDS)))
    ap.add_argument("--students", default=",".join(STUDENTS))
    ap.add_argument("--weeks", type=int, default=WEEKS)
    ap.add_argument("--out", default="experiments/t020/out/e7/raw.jsonl")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    out = Path(a.out)
    done = set()
    if out.exists():
        for l in out.read_text().splitlines():
            r = json.loads(l); done.add((r["cfg"], r["sid"], r["seed"]))
    jobs = [(c, p, s, int(sd)) for sd in a.seeds.split(",") for c, p in configs() if not only or c in only
            for s in a.students.split(",") if (c, s, int(sd)) not in done]  # seed outermost: a partial run still covers every config
    print(len(jobs), "runs", flush=True)
    with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as ex, out.open("a") as f:
        futs = [ex.submit(task, c, p, s, sd, a.weeks) for c, p, s, sd in jobs]
        for fu in as_completed(futs):
            r = fu.result(); f.write(json.dumps(r) + "\n"); f.flush(); print(r["cfg"], r["sid"], r["seed"], r["secs"], flush=True)


if __name__ == "__main__":
    main()
