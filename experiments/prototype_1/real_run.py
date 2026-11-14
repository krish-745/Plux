"""Closed-loop run of the prototype on real team data (an experiment, stream 5).

    pull:   experiments/kg/pull.sh ; experiments/kg/build.py identity ; experiments/prototype_1/pull_students.sh
    run:    python -m experiments.prototype_1.real_run [--students N01,S001 | --n 12] [--weeks 6] [--seed 0]

For each student: plan, then for each week do what the plan's week says, answering from the student's hidden truth,
feed each answer back in as evidence, and let the pipeline re-plan. The truth is read here only to answer questions
and to score; the pipeline never sees it.

The answer rule is sim-1's (`evals/README.md`): P(correct) = 0.2 + 0.75 * Phi((mastery - difficulty) / 0.15), one
right or wrong answer per item, and learning closes 10% of the gap (40% of that on a miss). Two differences: sim-1 has
no leaf-level truth, so the truth here is per leaf (`realdata.leaf_truth`); and real questions carry no
difficulty, so each item gets a fixed one from its id, between 0.3 and 0.7. This is a wiring check of the
pipeline on real data, not a T010 result and not stream 2's simulator.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
import time
from collections import Counter

from experiments.kg import kglib
from experiments.prototype_1 import realdata as R
from experiments.prototype_1.event_store import Store
from experiments.prototype_1.graph import KnowledgeGraph
from experiments.prototype_1.rules import REAL_RULES
from experiments.prototype_1.orchestrator import Buddy, PlanInvalid
from experiments.prototype_1.schemas import Calibration, EvidenceEvent

GUESS, SLIP_CEIL, SPREAD = 0.2, 0.75, 0.15  # sim-1's answer curve
LEARN = 0.10  # share of the gap to 1.0 closed by one attempt; 40% of that on a miss (sim-1's rule)
DIFFICULTY_RANGE = (0.3, 0.7)
FALSE_PROVEN_BELOW = (0.60, 0.80)  # "proven" while the true mastery is under this; 0.8 is the harness's bar
DAYS_PER_WEEK = 7.0
ACTIVITY_SIGNAL = {"quiz_item": "diagnostic_quiz", "active_exercise": "active_exercise"}


def make_world(program: str = "cse", goals_from: str = "kg"):
    g = kglib.load(program)
    cards = R.load_cards()
    idx = R.GraphIndex(g)
    c2l = R.card_leaves(cards, idx)
    kg = KnowledgeGraph(R.build_seed(g, cards, goals_from))
    return kg, c2l


def difficulty_of(item_id: str) -> float:
    """A fixed difficulty per item, from its id, so a rerun asks the same thing."""
    if item_id.startswith("syn:"):  # placeholder questions (experiments only): 01,02,03 at 1/6, 3/6, 5/6 of the range
        lo, hi = DIFFICULTY_RANGE
        return lo + (hi - lo) * ((2 * (int(item_id.rsplit(":", 1)[1]) - 1) + 1) / 6.0)
    u = int(hashlib.sha256(item_id.encode()).hexdigest()[:8], 16) / 2**32
    lo, hi = DIFFICULTY_RANGE
    return lo + (hi - lo) * u


def p_correct(mastery: float, difficulty: float) -> float:
    return GUESS + SLIP_CEIL * 0.5 * (1.0 + math.erf((mastery - difficulty) / SPREAD / math.sqrt(2.0)))


def week_items(plan: dict) -> list[tuple[str, dict]]:
    """(micro, item) pairs the plan asks the student to do this week, in order. Reading is not assessed."""
    return [(b["micro"], it) for b in plan["week"]["blocks"] for it in b["items"] if it["activity"] in ACTIVITY_SIGNAL]


TRUTH_FLOOR = 0.30  # forgetting never takes a topic below this (sim-1 decays toward a retained floor)


def decay_truth(truth: dict[str, float], days: float, half_life: float) -> dict[str, float]:
    """Exponential forgetting toward a floor, as sim-1 does. Topics already under the floor are left alone."""
    k = 0.5 ** (days / half_life)
    return {t: (TRUTH_FLOOR + (m - TRUTH_FLOOR) * k if m > TRUTH_FLOOR else m) for t, m in truth.items()}


def run_student(
    buddy: Buddy,
    sid: str,
    truth: dict[str, float],
    weeks: int,
    seed: int,
    skip_p: float = 0.0,
    forget_h: float | None = None,
    on_answer=None,
    observer=None,
) -> dict:
    """`observer(w, plan)`, if given, sees the plan the student faces at the start of each week (before skip)."""
    rng = random.Random(f"{sid}-{seed}-answers")
    skip_rng = random.Random(f"{sid}-{seed}-skips")
    truth = dict(truth)  # learning changes it
    st = buddy.store
    prior = {k: v.predicted_mean for k, v in st.states(sid).items()}
    buddy.initial_plan(sid)
    log = {"invalid": 0, "events": 0, "versions_changed": 0, "triggers": Counter(), "weeks": []}
    for w in range(weeks):
        st.now_days = (
            w * DAYS_PER_WEEK
        )  # the planner reads state projected to today (a no-op without a projecting variant)
        if forget_h and w > 0:
            truth = decay_truth(truth, DAYS_PER_WEEK, forget_h)
        _, plan = st.latest_plan(sid)
        if observer is not None:
            observer(w, plan)
        items = week_items(plan)
        if skip_rng.random() < skip_p or not items:
            log["weeks"].append(0)
            continue
        for k, (micro, it) in enumerate(items):
            right = rng.random() < p_correct(truth[micro], difficulty_of(it["id"]))
            score = 100.0 if right else 0.0
            truth[micro] += (1.0 - truth[micro]) * LEARN * (1.0 if right else 0.4)
            ev = EvidenceEvent(
                event_id=0,
                student_id=sid,
                node_id=micro,
                item_id=it["id"],
                signal_type=ACTIVITY_SIGNAL[it["activity"]],
                raw_score=round(score, 1),
                time_spent_mins=float(it["minutes"]),
                expected_time_mins=float(it["minutes"]),
                timestamp_days=w * DAYS_PER_WEEK + k * 0.01,
            )
            try:
                out = buddy.process_event(ev)
            except PlanInvalid:
                log["invalid"] += 1
                if on_answer:  # experiments only: the event was logged before the plan failed
                    on_answer(sid, micro, it, right, truth[micro], ev.timestamp_days, buddy)
                continue
            if on_answer:  # experiments only (t020 e12): watch the answer stream; default None leaves the run unchanged
                on_answer(sid, micro, it, right, truth[micro], ev.timestamp_days, buddy)
            log["events"] += 1
            log["versions_changed"] += bool(out["changed"])
            log["triggers"].update(t for t in out["triggers"] if t != "NO_TRIGGER")
        if buddy.replan == "session":  # the week's answers are one study session: recompose once, at its end
            out = buddy.flush_session(sid)
            if out is not None:
                log["versions_changed"] += bool(out["changed"])
                log["triggers"].update(t for t in out["triggers"] if t != "NO_TRIGGER")
        log["weeks"].append(len(items))
    st.now_days = weeks * DAYS_PER_WEEK
    if forget_h:
        truth = decay_truth(truth, DAYS_PER_WEEK, forget_h)
    states = st.planning_states(sid)  # the belief a planner would use on the last day
    log["courses_planned"] = sum(len(v) for v in st.latest_plan(sid)[1]["semesters"].values())
    log["_states"], log["_truth"], log["_prior"] = states, truth, prior
    return log


def score(log: dict) -> dict:
    """Error of the pipeline's belief against the hidden truth, on the leaves it assessed."""
    states, prior = log["_states"], log["_prior"]
    seen = [k for k, s in states.items() if s.assessments_taken > 0]
    out = {
        "assessed_leaves": len(seen),
        "events": log["events"],
        "invalid_plans": log["invalid"],
        "courses_planned": log["courses_planned"],
    }
    if seen:
        # belief against the truth now; the prior is the no-update baseline (a pipeline that learned nothing)
        end = log["_truth"]
        out["mae_after"] = round(statistics.fmean(abs(states[k].predicted_mean - end[k]) for k in seen), 3)
        out["mae_prior_on_same_leaves"] = round(statistics.fmean(abs(prior[k] - end[k]) for k in seen), 3)
        proven = [k for k in seen if states[k].proficiency_demonstrated]
        out["proven"] = len(proven)
        for bar in FALSE_PROVEN_BELOW:
            out[f"false_proven_{bar}"] = sum(1 for k in proven if end[k] < bar)
    return out


def run_cohort(kg, profs, truths, weeks, seed, engine="V0_baseline", skip_p=0.0, forget_h=None):
    """Run every student on one belief-update variant. Returns (scored rows, trigger counts)."""
    from experiments.prototype_1 import kt_variants as V

    rows, trig = [], Counter()
    with V.installed(V.VARIANTS[engine]):
        buddy = Buddy(Store(kg, Calibration()), rules=dict(REAL_RULES))
        buddy.store.reset_all(profs)
        for p in profs:
            sid = p["student_id"]
            log = run_student(buddy, sid, dict(truths[sid]), weeks, seed, skip_p, forget_h)
            s = score(log)
            s["id"] = sid
            trig.update(log["triggers"])
            rows.append(s)
    return rows, trig


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", help="comma-separated ids; default is the first --n")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--weeks", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--goals", choices=("kg", "cards"), default="kg", help="where the sde and ai goals come from")
    ap.add_argument("--engine", default="V0_baseline", help="a variant from kt_variants.VARIANTS")
    ap.add_argument("--skip-p", type=float, default=0.0, help="chance a student skips a week")
    ap.add_argument("--forget-h", type=float, default=None, help="half-life in days of the hidden truth's forgetting")
    a = ap.parse_args()
    kg, c2l = make_world(goals_from=a.goals)
    ids = a.students.split(",") if a.students else R.student_ids()[: a.n]
    leaves = sorted(kg.micro)
    profs, truths = [], {}
    for sid in ids:
        p, h = R.read_student(sid)
        profs.append(R.profile_dict(p, kg, c2l))
        truths[sid] = R.leaf_truth(h, c2l, leaves, a.seed)
    t0 = time.time()
    rows, trig = run_cohort(kg, profs, truths, a.weeks, a.seed, a.engine, a.skip_p, a.forget_h)
    print(f"{len(ids)} students, {a.weeks} weeks, seed {a.seed}, engine {a.engine}, {time.time() - t0:.1f}s")
    for r in rows:
        print(json.dumps(r))
    done = [r for r in rows if "mae_after" in r]
    if done:
        print(
            "mean MAE after:",
            round(statistics.fmean(r["mae_after"] for r in done), 3),
            "| prior MAE on the same leaves:",
            round(statistics.fmean(r["mae_prior_on_same_leaves"] for r in done), 3),
        )
        fp = {bar: sum(r[f"false_proven_{bar}"] for r in done) for bar in FALSE_PROVEN_BELOW}
        print("proven:", sum(r["proven"] for r in done), "| false proven, by true mastery below:", fp)
    print(
        "invalid plans:",
        sum(r["invalid_plans"] for r in rows),
        "| students with no courses planned:",
        sum(1 for r in rows if r["courses_planned"] == 0),
        "| with an empty week at the start:",
        sum(1 for r in rows if r["events"] == 0),
    )
    print("triggers:", dict(trig))


if __name__ == "__main__":
    main()
