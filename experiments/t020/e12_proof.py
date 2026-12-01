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
`run --students-root <dev evals/students>` uses the T045 manifest, watches arm d and the level settings,
and runs all 132 simulated students across seeds 0, 1 and 2.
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
from contextlib import ExitStack
from functools import lru_cache
from unittest.mock import patch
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

@lru_cache(maxsize=1)
def load_graph(ref=None):
    if ref:
        return json.loads(subprocess.check_output(
            ["git", "-C", str(REPO), "show", f"{ref}:kg/cs/cse/out/graph.json"]
        ))
    from experiments.kg import kglib

    return kglib.load("cse")


@lru_cache(maxsize=2)
def make_world(pad: int, *, graph_ref=None):
    from experiments.prototype_1 import realdata as R
    from experiments.prototype_1.graph import KnowledgeGraph

    class SimulationGraph(KnowledgeGraph):
        """Index immutable catalogue queries repeated on every e12 replan."""

        def rebuild(self):
            super().rebuild()
            self._resources_by_topic = defaultdict(list)
            for resource in sorted(self.resources.values(), key=lambda r: r.id):
                self._resources_by_topic[resource.micro].append(resource)
            self._simulation_topo = super().topo_micro() if self._topo_pos else None
            self._simulation_descendants = {}
            self._simulation_prereqs = {}

        def resources_for(self, micro):
            return list(self._resources_by_topic.get(micro, ()))

        def topo_micro(self):
            return list(self._simulation_topo) if self._simulation_topo is not None else super().topo_micro()

        def descendants(self, micro):
            if micro not in self._simulation_descendants:
                self._simulation_descendants[micro] = super().descendants(micro)
            return set(self._simulation_descendants[micro])

        def prereqs(self, micro):
            if micro not in self._simulation_prereqs:
                self._simulation_prereqs[micro] = super().prereqs(micro)
            return list(self._simulation_prereqs[micro])

    g = load_graph(graph_ref or os.environ.get("E12_GRAPH_REF"))
    cards = R.load_cards()
    idx = R.GraphIndex(g)
    c2l = R.card_leaves(cards, idx)
    seed = R.build_seed(g, cards, "kg")
    if os.environ.get("E12_STUDENTS_ROOT"):
        from experiments.t045.cohort import add_goals

        add_goals(seed)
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
    return SimulationGraph(seed), c2l


def qcount(kg, leaf) -> int:
    return len({r.source for r in kg.resources_for(leaf) if not r.passive})


# ------------------------------------------------------------------ watching the answer stream

@lru_cache(maxsize=1)
def _fast_tracker():
    from evals import t020_plus as TP

    return TP.bar_plus(fastk=True)


def _tracker(arm, leaf):
    from experiments.t020 import common as C
    from experiments.t020 import models as M

    tracker = M.BarPlusElo if arm == "b" else _fast_tracker()
    return tracker(C.harness(include_hidden=False), leaf, threshold=THRESH)


def padded_difficulty(item_id, original):
    if item_id.startswith("syn:"):
        from experiments.prototype_1.real_run import DIFFICULTY_RANGE

        lo, hi = DIFFICULTY_RANGE
        return lo + (hi - lo) * (2 * int(item_id.rsplit(":", 1)[1]) - 1) / 6
    return original(item_id)


def run_job(job, *, student_reader=None, profile_adapter=None, extra_watcher=None, watch_proof=True):
    sid, seed, pad, mode, weeks = job
    from experiments.prototype_1 import kt_engine as kt
    from experiments.prototype_1 import kt_variants as V
    from experiments.prototype_1 import real_run as RR
    from experiments.prototype_1 import realdata as R
    from experiments.prototype_1.event_store import Store
    from experiments.prototype_1.orchestrator import Buddy
    from experiments.prototype_1.rules import REAL_RULES
    from experiments.prototype_1.schemas import Calibration
    from experiments.t020 import common as C
    from experiments.t020 import models as M

    kg, c2l = make_world(pad)
    p, h = (student_reader or R.read_student)(sid)
    prof = (profile_adapter or R.profile_dict)(p, kg, c2l)
    truth = R.leaf_truth(h, c2l, sorted(kg.micro), seed)
    harness = C.harness(include_hidden=False)
    watcher = extra_watcher(kg, prof) if extra_watcher else None
    closed = None if mode == "open" else mode[-1]
    proof_watchers = ("b", "c") if watch_proof else ()
    arms = (("a",) if not closed and watch_proof else ()) + proof_watchers
    trackers, stats, seen = {}, {}, set()

    class WatchedStore(Store):
        def _create(self):
            super()._create()
            self._raw_states = {}
            self._projected = {}
            self._dirty = set()
            self._projected_day = None

        def _write_states(self, student_id, states):
            super()._write_states(student_id, states)
            # One store serves one simulation. Project again only after the clock or a topic changes.
            self._raw_states.update(states)
            self._dirty.update(states)

        def states(self, student_id):
            return self._raw_states.copy()

        def planning_states(self, student_id):
            if self.now_days is None:
                return self.states(student_id)
            if self._projected_day != self.now_days:
                self._projected_day = self.now_days
                self._dirty.update(self._raw_states)
            for node in self._dirty:
                self._projected[node] = kt.project_state_at(self._raw_states[node], self.now_days, self.calib)
            self._dirty.clear()
            return {node: self._projected[node] for node in self._raw_states}

        def append_event(self, event):
            e, prev, new = super().append_event(event)
            if e.signal_type not in ("diagnostic_quiz", "active_exercise"):
                return e, prev, new
            node = e.node_id
            resource = kg.resources[e.item_id]
            question = resource.source
            right = e.raw_score >= 50
            check = e.signal_type == "diagnostic_quiz"
            obs = M.Obs(question, harness.to_elo(RR.difficulty_of(e.item_id)), right, False,
                        question not in seen, "check" if check else "practice", e.timestamp_days)
            seen.add(question)
            if node not in trackers:
                trackers[node] = {arm: _tracker(arm, node) for arm in proof_watchers}
                stats[node] = dict(answers=0, checks=0, qs=set(), first={})
            for tracker in trackers[node].values():
                tracker.observe(obs)
            st = stats[node]
            st["answers"] += 1
            st["checks"] += check
            st["qs"].add(question)
            # real_run updates simulated truth before it submits each answer. Mirror that update for scoring.
            truth[node] += (1.0 - truth[node]) * RR.LEARN * (1.0 if right else 0.4)
            first = st["first"]
            for arm in arms:
                if arm not in first and (new.proficiency_demonstrated if arm == "a" else trackers[node][arm].proven):
                    first[arm] = dict(answers=st["answers"], checks=st["checks"], truth=truth[node],
                                      day=obs.day, qs=len(st["qs"]))
            if watcher:
                watcher.observe(node, resource, obs, st["checks"], truth[node], trackers[node].get("c"), e)
            if closed:
                new = new.model_copy(update={"proficiency_demonstrated": bool(trackers[node][closed].proven)})
                self._write_states(sid, {node: new})
                self.db.commit()
            return e, prev, new

    with ExitStack() as stack:
        stack.enter_context(V.installed(V.VARIANTS["V7_floor_decay"]))
        if pad:
            original = RR.difficulty_of
            stack.enter_context(patch.object(RR, "difficulty_of", lambda item: padded_difficulty(item, original)))
        if closed:
            project = kt.project_state_at
            stack.enter_context(patch.object(kt, "project_state_at", lambda s, d, c: _proj(project, s, d, c)))
        store = WatchedStore(kg, Calibration())
        stack.callback(store.db.close)
        buddy = Buddy(store, rules=dict(REAL_RULES))
        store.reset_all([prof])
        log = RR.run_student(buddy, sid, dict(truth), weeks, seed, replan="answer")

    end, states = log["_truth"], log["_states"]
    if any(end[node] != truth[node] for node in truth):
        raise RuntimeError("watcher ground truth diverged from the simulator")
    goal_id = prof["goal_id"]
    targets = sorted(kg.goals[goal_id].targets)
    topics = {}
    for node, st in stats.items():
        rec = dict(answers=st["answers"], checks=st["checks"], seen=len(st["qs"]), qcount=qcount(kg, node),
                   end_truth=end[node], first=st["first"])
        for arm, tracker in trackers[node].items():
            rec[f"belief_{arm}"] = tracker.belief()
            rec[f"bar_{arm}"] = bool(tracker.bar.proven)
            rec[f"elo_{arm}"] = tracker.belief() >= THRESH
        if node in states:
            rec["belief_a"] = states[node].predicted_mean
            rec["v7_end"] = bool(states[node].proficiency_demonstrated)
        topics[node] = rec
    result = dict(sid=sid, seed=seed, pad=pad, mode=mode, goal=goal_id, arms=list(arms), topics=topics,
                  targets={t: end[t] for t in targets}, events=log["events"], invalid=log["invalid"])
    if watcher:
        result["watcher"] = watcher.result()
    return result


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
    ap.add_argument("--students")
    ap.add_argument("--students-root", type=Path, help="use the full T045 dev cohort in paired run mode")
    ap.add_argument("--weeks", type=int, default=WEEKS)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--seeds", default="0,1,2")
    a = ap.parse_args()
    out = Path(a.out)
    if a.students_root:
        from experiments.t045.sweep import GRAPH_REF, run

        if a.cmd != "run" or a.students is not None or a.seeds != "0,1,2" or a.pad != 0 or not HP:
            ap.error("the dev cohort uses run mode, the full manifest, seeds 0,1,2, the unpadded bank and HARNESS_PATH")
        run(a.students_root, Path(HP), os.environ.get("E12_GRAPH_REF", GRAPH_REF), out, "run", a.weeks, a.procs)
        return
    out.mkdir(parents=True, exist_ok=True)
    tag = f"pad{a.pad}"
    if a.cmd in ("run", "closed"):
        sids = (a.students or DEFAULT_STUDENTS).split(",")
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
