"""E5: spaced reviews inside the real week (prototype_1 closed loop, 14 weeks).

    python -m experiments.t020.e5_reviews [--weeks 14] [--seeds 0 1 2] [--students ...] [--arms ...] [--workers 4]

Arms (all use the proof rule CARD-09 bar + Elo >= 0.85, see prototype_1/proof.py, NOT the V7 gate):
  control   no reviews
  A         D017 ladder 1,3,7,14,30,60,120; CARD-11 demotion (1 fail = Review due, 2 in a row = Practising)
  B         same ladder; one failed review = back to Practising
  A_cap25   A with reviews capped at 25% of the week (run only if A takes more than 25%)
Same loop as full_run (engine V7_floor_decay, skip 0.1, forgetting half-life 60 days). Answers are paired across arms:
the random draw for an item depends only on (student, seed, item, how many times that item was asked).
Truth = the hidden per-leaf mastery at the moment of each decision.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.kg import kglib
from experiments.prototype_1 import kt_variants as V
from experiments.prototype_1 import realdata as R
from experiments.prototype_1.event_store import Store
from experiments.prototype_1.full_run import DEFAULT_STUDENTS
from experiments.prototype_1.orchestrator import Buddy, PlanInvalid
from experiments.prototype_1.proof import ProofTracker
from experiments.prototype_1.real_run import ACTIVITY_SIGNAL, DAYS_PER_WEEK, LEARN, decay_truth, difficulty_of, make_world, p_correct
from experiments.prototype_1.rules import REAL_RULES
from experiments.prototype_1.schemas import Calibration, EvidenceEvent

OUT = Path(__file__).resolve().parent / "out" / "e5"
SKIP_P, FORGET_H, ENGINE, GOAL_BAR = 0.1, 60.0, "V7_floor_decay", 0.70
ARMS = {
    "control": dict(demotion="none", reviews=False, cap=None),
    "A": dict(demotion="card11", reviews=True, cap=None),
    "B": dict(demotion="one_fail", reviews=True, cap=None),
    "A_cap25": dict(demotion="card11", reviews=True, cap=0.25),
}


def draw(sid, seed, item, n):
    return random.Random(hashlib.sha256(f"{sid}|{seed}|{item}|{n}".encode()).hexdigest()).random()


def run_job(job):
    arm, sid, seed, weeks = job
    cfg = ARMS[arm]
    t0 = time.time()
    kg, c2l = make_world()
    leaves = sorted(kg.micro)
    p, h = R.read_student(sid)
    prof = R.profile_dict(p, kg, c2l)
    truth = dict(R.leaf_truth(h, c2l, leaves, seed))
    skip_rng = random.Random(f"{sid}-{seed}-skips")
    asked: dict[str, int] = {}
    proof = ProofTracker(cfg["demotion"])
    rules = dict(REAL_RULES, reviews=cfg["reviews"], review_cap_share=cfg["cap"])
    wk_rows, reviews, lapsed_topic_weeks, events = [], [], 0, 0
    with V.installed(V.VARIANTS[ENGINE]):
        st = Store(kg, Calibration())
        st.proof = proof
        buddy = Buddy(st, rules=rules)
        st.reset_all([prof])
        buddy.initial_plan(sid)
        for w in range(weeks):
            day0 = w * DAYS_PER_WEEK
            st.now_days = day0
            if w > 0:
                truth = decay_truth(truth, DAYS_PER_WEEK, FORGET_H)
            lapsed_topic_weeks += sum(1 for (s, n), t in proof.t.items() if s == sid and t.state == "Proven" and truth[n] < GOAL_BAR)
            buddy.refresh_week(sid)
            plan = st.latest_plan(sid)[1]["week"]
            items = [(b["micro"], it, b["reason"]) for b in plan["blocks"] for it in b["items"] if it["activity"] in ACTIVITY_SIGNAL]
            rmin = sum(it["minutes"] for b in plan["blocks"] if b["reason"] == "REVIEW" for it in b["items"])
            skipped = skip_rng.random() < SKIP_P or not items
            wk_rows.append(dict(week=w + 1, skipped=skipped, budget=plan["budget_minutes"], total=plan["minutes"], review=rmin,
                                n_reviews=sum(1 for b in plan["blocks"] if b["reason"] == "REVIEW"),
                                review_skipped=len(plan.get("reviews_skipped", [])), deferred=len(plan["deferred"])))
            if skipped:
                continue
            for k, (micro, it, reason) in enumerate(items):
                n = asked.get(it["id"], 0)
                asked[it["id"]] = n + 1
                d = difficulty_of(it["id"])
                true_before = truth[micro]
                right = draw(sid, seed, it["id"], n) < p_correct(true_before, d)
                truth[micro] += (1.0 - truth[micro]) * LEARN * (1.0 if right else 0.4)
                day = day0 + k * 0.01
                if reason == "REVIEW":
                    new_state = proof.review_result(sid, micro, right, day)
                    reviews.append(dict(week=w + 1, node=micro, true=round(true_before, 3), passed=right, state=new_state,
                                        minutes=it["minutes"]))
                else:
                    proof.observe(sid, micro, it["id"], it["activity"], right, d, day)
                ev = EvidenceEvent(event_id=0, student_id=sid, node_id=micro, item_id=it["id"],
                                   signal_type=ACTIVITY_SIGNAL[it["activity"]], raw_score=100.0 if right else 0.0,
                                   time_spent_mins=float(it["minutes"]), expected_time_mins=float(it["minutes"]), timestamp_days=day)
                try:
                    buddy.process_event(ev)
                    events += 1
                except PlanInvalid:
                    wk_rows[-1]["invalid"] = wk_rows[-1].get("invalid", 0) + 1
        truth = decay_truth(truth, DAYS_PER_WEEK, FORGET_H)  # to the end of week 14, like real_run
    goal = kg.goals[prof["goal_id"]]
    targets = [t for t in goal.targets if t in truth and t not in set(prof.get("locked_out_nodes", []))]
    proven_now = [n for (s, n), t in proof.t.items() if t.state == "Proven"]
    return dict(arm=arm, sid=sid, seed=seed, weeks=weeks, events=events, secs=round(time.time() - t0),
                targets=len(targets), targets_ok=sum(truth[t] >= GOAL_BAR for t in targets),
                target_mean=round(sum(truth[t] for t in targets) / max(1, len(targets)), 3),
                proven_ever=sum(1 for r in proof.log if r["event"] == "proven"),
                proven_end=len(proven_now), proven_end_lapsed=sum(truth[n] < GOAL_BAR for n in proven_now),
                lapsed_days=lapsed_topic_weeks * DAYS_PER_WEEK,
                demotions=sum(1 for r in proof.log if r["event"] == "demoted"),
                review_due=sum(1 for r in proof.log if r["event"] == "review_due"),
                week_rows=wk_rows, reviews=reviews)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=14)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--students", default=DEFAULT_STUDENTS)
    ap.add_argument("--arms", nargs="+", default=["control", "A", "B"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tag", default="main")
    a = ap.parse_args(argv)
    jobs = [(arm, sid, s, a.weeks) for s in a.seeds for sid in a.students.split(",") for arm in a.arms]
    OUT.mkdir(parents=True, exist_ok=True)
    res = []
    with ProcessPoolExecutor(a.workers) as ex:
        for r in ex.map(run_job, jobs):
            res.append(r)
            print(r["arm"], r["sid"], r["seed"], "secs", r["secs"], "proven", r["proven_ever"], "reviews", len(r["reviews"]),
                  "targets", r["targets_ok"], "/", r["targets"], flush=True)
            (OUT / f"raw_{a.tag}.json").write_text(json.dumps(dict(
                provenance=dict(graph=kglib.base_source()["commit"], branch="8f5b5c0", harness="af107e4"),
                params=dict(weeks=a.weeks, seeds=a.seeds, skip=SKIP_P, forget_h=FORGET_H, engine=ENGINE, goal_bar=GOAL_BAR),
                runs=res), indent=1))


if __name__ == "__main__":
    main()
