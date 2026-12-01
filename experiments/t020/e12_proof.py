"""T020 e12: the new proof rule (CARD-09 bar + Elo >= 0.85) on the real graph, at topic (leaf) level.

    HARNESS_PATH=<wbs/2.2-harness checkout> python -m experiments.t020.e12_proof run  --out experiments/t020/out/e12 [--pad 0|3]
    HARNESS_PATH=...                       python -m experiments.t020.e12_proof closed --out ... [--pad 0|3]
    python -m experiments.t020.e12_proof coverage --out ...            (experiment 2a, no simulation)
    python -m experiments.t020.e12_proof report --out ...              (aggregate the json files)

Arms (parameters fixed before the first run, written to the results json):
  a  V7 gate as today: p_mastery >= 0.85, n >= 3, lcb_25 >= 0.70, fed 0/100 scores by real_run.
  b  CARD-09 bar (engine.cards.card_state, via t020 models.PrdBar) + Elo >= 0.85, steady K = 0.4 (BarPlusElo).
  c  CARD-09 bar + Elo >= 0.85 with the fast-K schedule of t020_plus (k * (2 / (1 + 0.15 n) + 0.5)).
`run` is paired: one simulation per student-seed (arm a's closed loop) and arms b and c watch the same answers.
`closed` makes b or c drive the plan (their Proven replaces the V7 flag the planner reads), seed 0 only.
Elo difficulty b = to_elo(item difficulty), the same convention as the T020 loop. Quiz items are checks (strong when
passed on a question the student has not seen); active exercises are practice (medium). The prototype has no hints, so
every answer is "alone". A question is identified by the graph's question id (the ex_ and quiz_ copies of one question
are the same question).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HP = os.environ.get("HARNESS_PATH", "")
os.environ.setdefault("T020_PATH", str(REPO))
for p in (HP, str(REPO)):
    if p and p not in sys.path:
        sys.path.insert(0, p)

DEFAULT_STUDENTS = "S028,S026,S013,N01,S004"
SEEDS = (0, 1, 2)
WEEKS = 8
THRESH = 0.85
PAD_TO = 3
GOALS = ("GOAL_SDE", "GOAL_AI")


# ------------------------------------------------------------------ world

def make_world(pad: int):
    from experiments.kg import kglib
    from experiments.prototype_1 import realdata as R
    from experiments.prototype_1.graph import KnowledgeGraph
    g = kglib.load("cse")
    cards = R.load_cards()
    idx = R.GraphIndex(g)
    c2l = R.card_leaves(cards, idx)
    seed = R.build_seed(g, cards, "kg")
    if pad:
        have = defaultdict(set)
        for r in seed["resources"]:
            if r["activity"] in ("quiz_item", "active_exercise"):
                have[r["micro"]].add(r["source"])
        leaves = [m["id"] if isinstance(m, dict) else m for m in seed["micro"]] if "micro" in seed else None
        assert leaves, "seed has no micro list"
        for lf in leaves:
            for n in range(len(have[lf]) + 1, pad + 1):
                nn = f"{n:02d}"
                seed["resources"].append(dict(id=f"syn:{lf}:{nn}", micro=lf, activity="quiz_item", minutes=3,
                                              source=f"syn:{lf}:{nn}", passive=False, format="mcq", time_basis="default"))
    return KnowledgeGraph(seed), c2l


def qcount(kg, leaf) -> int:
    return len({r.source for r in kg.resources_for(leaf) if not r.passive})


# ------------------------------------------------------------------ watching the answer stream

W = {}  # per worker process: kg, trackers, seen, closed


def _tracker(arm, leaf):
    from experiments.t020 import common as C
    from experiments.t020 import models as M
    from evals import t020_plus as TP
    ctx = C.harness()
    if arm == "b":
        return M.BarPlusElo(ctx, leaf, threshold=THRESH)
    return TP.bar_plus(fastk=True)(ctx, leaf, threshold=THRESH)


def _install_store_patch():
    from experiments.prototype_1.event_store import Store
    from experiments.prototype_1 import kt_engine as kt
    from experiments.t020 import models as M
    from experiments.t020 import common as C
    if getattr(Store, "_e12", False):
        return
    orig = Store.append_event
    H = C.harness()

    def append_event(self, e):
        e2, prev, new = orig(self, e)
        if not W.get("on"):
            return e2, prev, new
        if e.signal_type not in ("diagnostic_quiz", "active_exercise"):
            return e2, prev, new
        sid, node = e.student_id, e.node_id
        res = W["kg"].resources.get(e.item_id)
        q = res.source if res else e.item_id
        seen = W["seen"].setdefault(sid, set())
        right = e.raw_score >= 50.0
        from experiments.prototype_1.real_run import difficulty_of
        o = M.Obs(q, H.to_elo(difficulty_of(e.item_id)), right, False, q not in seen,
                  "check" if e.signal_type == "diagnostic_quiz" else "practice", e.timestamp_days)
        seen.add(q)
        for arm in ("b", "c"):
            t = W["trk"].setdefault((sid, node, arm), _tracker(arm, node))
            t.observe(o)
        W["stat"].setdefault((sid, node), dict(answers=0, checks=0, qs=set()))
        st = W["stat"][(sid, node)]
        st["answers"] += 1
        st["checks"] += e.signal_type == "diagnostic_quiz"
        st["qs"].add(q)
        if W.get("closed"):
            new = new.model_copy(update={"proficiency_demonstrated": bool(W["trk"][(sid, node, W["closed"])].proven)})
            self._write_states(sid, {node: new})
            self.db.commit()
        return e2, prev, new

    Store.append_event = append_event
    Store._e12 = True


def run_job(job):
    sid, seed, pad, mode, weeks = job
    import random  # noqa: F401
    from experiments.prototype_1 import kt_engine as kt
    from experiments.prototype_1 import kt_variants as V
    from experiments.prototype_1 import realdata as R
    from experiments.prototype_1.event_store import Store
    from experiments.prototype_1.orchestrator import Buddy
    from experiments.prototype_1.real_run import run_student
    from experiments.prototype_1.rules import REAL_RULES
    from experiments.prototype_1.schemas import Calibration
    kg, c2l = make_world(pad)
    leaves = sorted(kg.micro)
    p, h = R.read_student(sid)
    prof = R.profile_dict(p, kg, c2l)
    truth = R.leaf_truth(h, c2l, leaves, seed)
    closed = None if mode == "open" else mode[-1]
    W.clear()
    W.update(on=True, kg=kg, trk={}, seen={}, stat={}, closed=closed, first={})
    _install_store_patch()

    def on_answer(sid_, micro, it, right, truth_after, day, buddy):
        key = (sid_, micro)
        st = W["stat"].get(key)
        if st is None:
            return
        for arm in ("a", "b", "c"):
            if (arm in W["first"].get(key, {})) or (arm == "a" and closed):
                continue
            if arm == "a":
                ok = buddy.store.state(sid_, micro).proficiency_demonstrated
            else:
                ok = W["trk"][(sid_, micro, arm)].proven
            if ok:
                W["first"].setdefault(key, {})[arm] = dict(answers=st["answers"], checks=st["checks"], truth=truth_after,
                                                           day=day, qs=len(st["qs"]))

    with V.installed(V.VARIANTS["V7_floor_decay"]):
        if closed:
            _f = kt.project_state_at
            kt.project_state_at = lambda s, d, c: _proj(_f, s, d, c)
        buddy = Buddy(Store(kg, Calibration()), rules=dict(REAL_RULES))
        buddy.store.reset_all([prof])
        log = run_student(buddy, sid, dict(truth), weeks, seed, 0.0, None, on_answer)
    end, states = log["_truth"], log["_states"]
    goal_id = prof["goal_id"]
    targets = sorted(kg.goals[goal_id].targets)
    arms = ("b", "c") if closed else ("a", "b", "c")
    topics = {}
    for (s_, node), st in W["stat"].items():
        rec = dict(answers=st["answers"], checks=st["checks"], seen=len(st["qs"]), qcount=qcount(kg, node),
                   end_truth=end[node], first=W["first"].get((s_, node), {}))
        for arm in ("b", "c"):
            t = W["trk"][(s_, node, arm)]
            rec[f"belief_{arm}"] = t.belief()
            rec[f"bar_{arm}"] = bool(t.bar.proven)
            rec[f"elo_{arm}"] = t.belief() >= THRESH
        if node in states:
            rec["belief_a"] = states[node].predicted_mean
            rec["v7_end"] = bool(states[node].proficiency_demonstrated)
        topics[node] = rec
    return dict(sid=sid, seed=seed, pad=pad, mode=mode, goal=goal_id, arms=list(arms), topics=topics,
                targets={t: end[t] for t in targets}, events=log["events"], invalid=log["invalid"])


def _proj(orig, state, day, calib):
    out = orig(state, day, calib)
    return out.model_copy(update={"proficiency_demonstrated": state.proficiency_demonstrated}) if out is not state else out


# ------------------------------------------------------------------ aggregate

def summarise(rec, arm):
    """Per student-seed metrics for one arm."""
    T = rec["topics"]
    proven = {k: v["first"][arm] for k, v in T.items() if arm in v["first"]}
    fp70 = sum(1 for f in proven.values() if f["truth"] < 0.70)
    fp80 = sum(1 for f in proven.values() if f["truth"] < 0.80)
    missed = [k for k, v in T.items() if v["end_truth"] >= 0.80 and k not in proven]
    assessed = [k for k, v in T.items() if v["answers"] > 0]
    if arm == "a":
        mae = [abs(T[k]["belief_a"] - T[k]["end_truth"]) for k in assessed if "belief_a" in T[k]]
    else:
        mae = [abs(T[k][f"belief_{arm}"] - T[k]["end_truth"]) for k in assessed]
    tg = rec["targets"]
    pr_t = [t for t in tg if t in proven]
    blocked = [k for k, v in T.items() if k not in proven and v["qcount"] > 0 and v["seen"] >= v["qcount"]]
    short = [k for k, v in T.items() if k not in proven and v["qcount"] < 2]
    return dict(
        topics_assessed=len(assessed), proven=len(proven), fp70=fp70, fp80=fp80,
        checks=[f["checks"] for f in proven.values()], answers=[f["answers"] for f in proven.values()],
        missed=len(missed), missed_pool=sum(1 for v in T.values() if v["end_truth"] >= 0.80),
        goal_true70=sum(1 for t in tg if tg[t] >= 0.70) / max(1, len(tg)),
        goal_proven_true70=sum(1 for t in pr_t if tg[t] >= 0.70) / max(1, len(tg)),
        goal_targets_assessed_proven=len(pr_t),
        mae=mae, blocked_exhausted=len(blocked), blocked_lt2=len(short),
        not_proven_bar_unmet=sum(1 for k, v in T.items() if k not in proven and arm != "a" and not v[f"bar_{arm}"]),
        not_proven_elo_low=sum(1 for k, v in T.items() if k not in proven and arm != "a" and v[f"bar_{arm}"] and not v[f"elo_{arm}"]),
    )


def agg(recs, arm):
    by_seed = defaultdict(list)
    for r in recs:
        if arm in r["arms"]:
            by_seed[r["seed"]].append(summarise(r, arm))
    out = {}
    tot = lambda rows, k: sum(x[k] for x in rows)
    per = {}
    for s, rows in sorted(by_seed.items()):
        chk = [c for x in rows for c in x["checks"]]
        mae = [m for x in rows for m in x["mae"]]
        per[s] = dict(
            proven=tot(rows, "proven"), assessed=tot(rows, "topics_assessed"), fp70=tot(rows, "fp70"), fp80=tot(rows, "fp80"),
            checks_to_proven=round(statistics.fmean(chk), 2) if chk else None,
            missed=tot(rows, "missed"), missed_pool=tot(rows, "missed_pool"),
            goal_true70=round(statistics.fmean(x["goal_true70"] for x in rows), 4),
            goal_proven_true70=round(statistics.fmean(x["goal_proven_true70"] for x in rows), 4),
            mae=round(statistics.fmean(mae), 4) if mae else None,
            blocked_exhausted=tot(rows, "blocked_exhausted"), blocked_lt2=tot(rows, "blocked_lt2"),
            bar_unmet=tot(rows, "not_proven_bar_unmet"), elo_low=tot(rows, "not_proven_elo_low"),
        )
    out["per_seed"] = per
    keys = ("proven", "assessed", "fp70", "fp80", "missed", "missed_pool", "goal_true70", "goal_proven_true70",
            "blocked_exhausted", "blocked_lt2", "bar_unmet", "elo_low")
    out["mean"] = {k: round(statistics.fmean(p[k] for p in per.values()), 3) for k in keys}
    for k in ("checks_to_proven", "mae"):
        v = [p[k] for p in per.values() if p[k] is not None]
        out["mean"][k] = round(statistics.fmean(v), 3) if v else None
    return out


def provenance():
    def commit(p):
        r = subprocess.run(["git", "-C", str(p), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        return r.stdout.strip()
    src = json.loads((REPO / "experiments" / "kg" / "base" / "SOURCE.json").read_text())
    return dict(graph=src["commit"], harness=commit(HP), branch="8f5b5c0", worktree_head=commit(REPO))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "closed", "coverage", "report"))
    ap.add_argument("--out", default=str(REPO / "experiments/t020/out/e12"))
    ap.add_argument("--pad", type=int, default=0)
    ap.add_argument("--students", default=DEFAULT_STUDENTS)
    ap.add_argument("--weeks", type=int, default=WEEKS)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--seeds", default="0,1,2")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tag = f"pad{a.pad}"
    if a.cmd in ("run", "closed"):
        sids = a.students.split(",")
        seeds = [int(x) for x in a.seeds.split(",")] if a.cmd == "run" else [0]
        modes = ["open"] if a.cmd == "run" else ["closed_b", "closed_c"]
        jobs = [(s, sd, a.pad, m, a.weeks) for m in modes for sd in seeds for s in sids]
        res = []
        with ProcessPoolExecutor(max_workers=a.procs) as ex:
            for r in ex.map(run_job, jobs):
                res.append(r)
                print(r["sid"], r["seed"], r["mode"], "events", r["events"], "proven b/c",
                      sum("b" in v["first"] for v in r["topics"].values()), sum("c" in v["first"] for v in r["topics"].values()),
                      flush=True)
        name = f"{a.cmd}_{tag}.json"
        (out / name).write_text(json.dumps(dict(provenance=provenance(), weeks=a.weeks, students=sids, seeds=seeds,
                                                 pad=a.pad, params=dict(threshold=THRESH, k=0.4, weeks=a.weeks), records=res),
                                            default=float))
        print("wrote", out / name)
    elif a.cmd == "coverage":
        kg, _ = make_world(0)
        cov = {}
        for g in GOALS:
            tg = sorted(kg.goals[g].targets)
            c = defaultdict(int)
            for t in tg:
                c[min(qcount(kg, t), 3)] += 1
            cov[g] = dict(targets=len(tg), q0=c[0], q1=c[1], q2=c[2], q3plus=c[3],
                          can_meet_bar=c[2] + c[3], can_meet_bar_and_one_review=c[3])
        (out / "coverage.json").write_text(json.dumps(dict(provenance=provenance(), coverage=cov), indent=1))
        print(json.dumps(cov, indent=1))
    else:
        for f in sorted(out.glob("run_pad*.json")) + sorted(out.glob("closed_pad*.json")):
            d = json.loads(f.read_text())
            print(f.name)
            for arm in [x for x in ("a", "b", "c") if any(x in r["arms"] for r in d["records"])]:
                r = agg(d["records"], arm)
                if r["per_seed"]:
                    print(" ", arm, json.dumps(r["mean"]))


if __name__ == "__main__":
    main()
