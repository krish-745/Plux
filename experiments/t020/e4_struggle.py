"""T020 experiment E4: struggle detection on real question counts, in the prototype.

    python -m experiments.t020.e4_struggle run  [--seeds 0 1 2] [--weeks 8] [--procs 4]
    python -m experiments.t020.e4_struggle report

Three detectors watch ONE answer stream (paired): the stream the prototype produces with its own T2 live.
  T2       today's triggers.py T2 (read from the real orchestrator output: T2 among the event's triggers).
  WS_LEAF  wheel-spin per leaf: >= 10 attempts on the leaf and never 3 right in a row in them. Restarts after a flag.
  WS_CARD  wheel-spin per card: the same rule over all attempts of a card (a course block of the week builder: the
           block's `course`; a block with no course, i.e. check/goal/remediation, is its own unit = the leaf).
Fixed before the first run:
  WS_N = 10, WS_RUN = 3. Truth for a unit after each answer: unit mastery < 0.70 AND not up by >= 0.05 over the last
  10 attempts on the unit (fewer if the unit has fewer; judged only from the 5th attempt on). Unit mastery = mean
  true mastery of the leaves the unit has attempted; progress compares the same leaves now and after attempt i-10.
  A struggle episode = a maximal run of consecutive judged answers on a unit with truth true.
Metrics: fires/100 answers; false alarms/100 answers outside struggle (fire where truth is false / answers where
truth is false); lead time (answers from episode start to first flag inside it; unflagged = full length); detection
rate; cannot-fire share = units that were ever in struggle whose whole run holds < 10 attempts.
Each detector is scored against its own unit's truth (T2 and WS_LEAF on the leaf, WS_CARD on the card) and, for
comparison, every detector against the leaf truth of the answer.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "experiments" / "t020" / "out" / "e4"
WS_N, WS_RUN = 10, 3
MASTERY_BAR, PROGRESS, WINDOW, MIN_JUDGED = 0.70, 0.05, 10, 5
DEFAULT_STUDENTS = "S028,S026,S013,N01,S004"
ENGINE, SKIP_P, FORGET_H = "V7_floor_decay", 0.1, 60.0  # full_run's defaults


class WheelSpin:
    """>= n attempts and never `run` right in a row, per unit; restarts after a flag."""

    def __init__(self, n=WS_N, run=WS_RUN):
        self.n, self.run, self.h = n, run, {}

    def observe(self, unit: str, right: bool) -> bool:
        a = self.h.setdefault(unit, {"n": 0, "streak": 0, "hit": False})
        a["n"] += 1
        a["streak"] = a["streak"] + 1 if right else 0
        a["hit"] = a["hit"] or a["streak"] >= self.run
        if a["n"] >= self.n and not a["hit"]:
            self.h[unit] = {"n": 0, "streak": 0, "hit": False}
            return True
        return False


class Unit:
    """Truth tracker for one unit (a leaf or a card)."""

    def __init__(self):
        self.snaps = []  # per attempt: {leaf: true mastery after the attempt} over the leaves attempted so far
        self.leaves = []

    def add(self, leaf: str, truth: dict):
        if leaf not in self.leaves:
            self.leaves.append(leaf)
        self.snaps.append({k: truth[k] for k in self.leaves})
        i = len(self.snaps)
        if i < MIN_JUDGED:
            return None
        ref = self.snaps[i - 1 - WINDOW] if i > WINDOW else self.snaps[0]
        now = statistics.fmean(self.snaps[-1][k] for k in ref)
        before = statistics.fmean(ref.values())
        mastery = statistics.fmean(self.snaps[-1].values())
        return mastery < MASTERY_BAR and now - before < PROGRESS


class Observer:
    def __init__(self):
        self.leaf_ws, self.card_ws = WheelSpin(), WheelSpin()
        self.leaf_u, self.card_u = defaultdict(Unit), defaultdict(Unit)
        self.rows = []
        self.effect = {"t2_events": 0, "t2_versions": 0, "versions": 0, "remediation_inserted": 0, "path_items": 0}
        self.seen = {}

    def __call__(self, e):
        micro, right, truth, out = e["micro"], e["right"], e["truth"], e["out"]
        card = next((b.get("course") for b in e["plan"]["week"]["blocks"] if b["micro"] == micro), None) or micro
        t2 = "T2_MICRO_STRUGGLE" in out["triggers"]
        eff = self.effect
        eff["versions"] += bool(out["changed"])
        if t2:
            eff["t2_events"] += 1
            eff["t2_versions"] += bool(out["changed"])
            rem = e["buddy"]._current(e["sid"]).get("remediation", {})
            if micro in rem and self.seen.get((e["sid"], micro)) != rem[micro]:
                eff["remediation_inserted"] += 1
                eff["path_items"] += len(rem[micro])
            self.seen[(e["sid"], micro)] = rem.get(micro)
        self.rows.append(
            dict(
                leaf=micro, card=card, right=bool(right), T2=t2,
                WS_LEAF=self.leaf_ws.observe(micro, right), WS_CARD=self.card_ws.observe(card, right),
                tl=self.leaf_u[micro].add(micro, truth), tc=self.card_u[card].add(micro, truth),
            )
        )


def worker(args):
    sid, seed, weeks = args
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from experiments.prototype_1 import kt_variants as V
    from experiments.prototype_1 import realdata as R
    from experiments.prototype_1.event_store import Store
    from experiments.prototype_1.orchestrator import Buddy
    from experiments.prototype_1.real_run import make_world, run_student
    from experiments.prototype_1.rules import REAL_RULES
    from experiments.prototype_1.schemas import Calibration

    kg, c2l = make_world()
    p, h = R.read_student(sid)
    prof = R.profile_dict(p, kg, c2l)
    truth = R.leaf_truth(h, c2l, sorted(kg.micro), seed)
    obs = Observer()
    with V.installed(V.VARIANTS[ENGINE]):
        buddy = Buddy(Store(kg, Calibration()), rules=dict(REAL_RULES))
        buddy.store.reset_all([prof])
        log = run_student(buddy, sid, truth, weeks, seed, SKIP_P, FORGET_H, on_answer=obs)
    res = dict(sid=sid, seed=seed, rows=obs.rows, effect=obs.effect, events=log["events"],
               triggers=dict(log["triggers"]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"raw_{sid}_{seed}.json").write_text(json.dumps(res))
    return sid, seed, len(obs.rows)


ARMS = {"T2": ("leaf", "tl"), "WS_LEAF": ("leaf", "tl"), "WS_CARD": ("card", "tc")}


def score_arm(runs, arm, unit_key, tkey):
    """runs: list of row lists (one per student-seed), scored against truth column `tkey` on units `unit_key`."""
    fires = answers = calm = false_alarms = 0
    leads, detected, eps, cant, struggle_units = [], 0, 0, 0, 0
    for rows in runs:
        by = defaultdict(list)
        for r in rows:
            by[r[unit_key]].append(r)
        for rs in by.values():
            hit_unit, i = False, 0
            while i < len(rs):
                t = rs[i][tkey]
                if t is None:
                    i += 1
                elif not t:
                    calm += 1
                    false_alarms += bool(rs[i][arm])
                    i += 1
                else:
                    j = i
                    while j < len(rs) and rs[j][tkey]:
                        j += 1
                    eps += 1
                    hit_unit = True
                    f = next((k - i for k in range(i, j) if rs[k][arm]), None)
                    leads.append(f if f is not None else j - i)
                    detected += f is not None
                    i = j
            struggle_units += hit_unit
            cant += hit_unit and len(rs) < WS_N
        answers += len(rows)
        fires += sum(bool(r[arm]) for r in rows)
    return dict(
        fires_per_100=round(100 * fires / max(answers, 1), 2),
        false_alarms_per_100_calm=round(100 * false_alarms / max(calm, 1), 2),
        fires=fires, answers=answers, false_alarms=false_alarms, calm_answers=calm,
        episodes=eps, detected=detected, detect_rate=round(detected / max(eps, 1), 3),
        lead_mean=round(statistics.fmean(leads), 2) if leads else None,
        lead_median=statistics.median(leads) if leads else None,
        struggle_units=struggle_units, cant_fire_units=cant,
        cant_fire_share=round(cant / max(struggle_units, 1), 3),
    )


def provenance():
    def git(*a, cwd=REPO):
        return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True).stdout.strip()

    hp = os.environ.get("HARNESS_PATH")
    return dict(
        graph=json.loads((REPO / "experiments/kg/base/SOURCE.json").read_text()).get("commit"),
        harness=git("rev-parse", "--short", "HEAD", cwd=hp) if hp else "not set",
        branch_commit=git("rev-parse", "--short", "HEAD"),
        params=dict(WS_N=WS_N, WS_RUN=WS_RUN, MASTERY_BAR=MASTERY_BAR, PROGRESS=PROGRESS, WINDOW=WINDOW,
                    MIN_JUDGED=MIN_JUDGED, engine=ENGINE, skip_p=SKIP_P, forget_h=FORGET_H),
    )


def report(seeds):
    raws = [json.loads(p.read_text()) for p in sorted(OUT.glob("raw_*.json"))]
    raws = [r for r in raws if r["seed"] in seeds]
    res = {"provenance": provenance(), "runs": [f"{r['sid']}_{r['seed']}" for r in raws],
           "own_truth": {}, "leaf_truth": {}, "per_seed": {}}
    for arm, (unit, tk) in ARMS.items():
        res["own_truth"][arm] = score_arm([r["rows"] for r in raws], arm, unit, tk)
        res["leaf_truth"][arm] = score_arm([r["rows"] for r in raws], arm, "leaf", "tl")
        res["per_seed"][arm] = {
            s: score_arm([r["rows"] for r in raws if r["seed"] == s], arm, unit, tk) for s in seeds
        }
    eff = defaultdict(int)
    for r in raws:
        for k, v in r["effect"].items():
            eff[k] += v
        eff["answers"] += r["events"]
    res["t2_plan_effect"] = dict(eff)
    res["per_run"] = {f"{r['sid']}_{r['seed']}": {**r["effect"], "answers": r["events"]} for r in raws}
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "report"))
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--students", default=DEFAULT_STUDENTS)
    ap.add_argument("--weeks", type=int, default=8)
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    if a.cmd == "run":
        jobs = [(s, sd, a.weeks) for sd in a.seeds for s in a.students.split(",")
                if not (OUT / f"raw_{s}_{sd}.json").exists()]
        with ProcessPoolExecutor(min(a.procs, 4)) as ex:
            for r in ex.map(worker, jobs):
                print("done", r, flush=True)
    else:
        print(json.dumps(report(a.seeds), indent=1))


if __name__ == "__main__":
    main()
