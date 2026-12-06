"""Step 3: mastery rules head to head on DBE-KT22 (README section 6).

Real logs do not say who truly mastered a skill, so false proofs can't be counted. Instead, for every rule, we find
the answer at which it would have certified each (student, skill), and look at what the student did next:
- held_up: share right among the next 3 answers on that skill (all are first tries on new questions);
- likely_false: share of proofs (with >= 2 later answers) where under half of the next 3 were right;
- later_day: share right on the first answer on a later day after the proof;
- coverage: share of (student, skill) streams with >= 4 answers that the rule ever certifies;
- answers_to_proof: answers used before certification.

Rules are reused, not rewritten:
- core_s2_070 / core_s2_080: experiments/core_loop_final/mastery.py MasteryScore (S2 Signal-Elo) with its own gate:
  ready + 2 clean passes on 2 different questions, then the next answer is the confirm (certify if right, unaided).
- s1_beta, s2_elo, s3_bkt, s4_grid: proof_gates_v2/scores.py make_score(...).ready(), inside the same
  ready -> 2 clean -> confirm wrapper, so only the score differs.
- gate_*: proof_gates_v2/gates.py gates (their own floors; certify on their CERTIFY decision).
- textbook baselines: 3 right in a row; BKT P(known) >= 0.95 (pooled BKT fitted on the training fold); refitted LKT
  predicting >= 0.80 on an average question (no guess floor).
A question is its own "family" (DBE has no item families). Expected time = the question's median answer time.

Run: .venv/bin/python -m experiments.kt_real_data.mastery_rules [--workers 6]
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from experiments.core_loop_final import mastery as CM
from experiments.knowledge_tracing_study.proof_gates_v2 import gates as G
from experiments.knowledge_tracing_study.proof_gates_v2 import scores as PS
from experiments.knowledge_tracing_study.proof_gates_v2.contracts import ProofItem, ProofResponse
from experiments.knowledge_tracing_study.xes3g5m_coldstart import models as X

from . import data as D
from .predict import answers_of, by_student, design, fit_bkt, item_params

OUT = Path(__file__).parent / "results"
NEXT_K = 3
CV = [f"cv{k}" for k in range(5)]

RULES = {
    "core_s2_070": "CORE LOOP: S2 Signal-Elo, cut 0.70 (bar 0.75) + 2 clean + confirm",
    "core_s2_080": "S2 Signal-Elo, cut 0.80 (bar 0.85) + 2 clean + confirm",
    "s1_beta": "S1 Signal-Beta score + same 2 clean + confirm",
    "s2_elo": "S2 Signal-Elo (proof_gates_v2 defaults) + same 2 clean + confirm",
    "s3_bkt": "S3 Signal-BKT score + same 2 clean + confirm",
    "s4_grid": "S4 Signal-Grid 1PL score + same 2 clean + confirm",
    "gate_structural_3of3": "3 of the last 3 clean answers right, 3 different questions",
    "gate_bayes_1pl_t08": "Bayes grid 1PL, P(theta > logit 0.8) >= 0.8, with guessing",
    "gate_sprt": "sequential probability ratio test on 1PL",
    "gate_proof_only_elo": "Elo on clean answers only, threshold 1.5",
    "three_in_a_row": "textbook: 3 right in a row",
    "bkt_095": "textbook: BKT P(known) >= 0.95 (pooled fit)",
    "lkt_080": "LKT (refitted) predicts >= 0.80 on an average question",
}


def _sig(cls, e: D.Event, kind: str, med: dict) -> object:
    return cls(at=e.at, kind=kind, item_id=e.question, family=e.question, fmt="mcq", n_options=e.n_options,
               difficulty=D.AUTHORED_TO_10[e.authored], first_correct=bool(e.y), final_correct=bool(e.y),
               attempts=1, hints_before_first=1 if e.hint else 0, hint_kinds=("nudge",) if e.hint else (),
               revealed=False, active_ms=int(e.seconds * 1000) if e.seconds else None,
               expected_ms=med.get(e.question, 30.0) * 1000, first_exposure=True, quiz_score=None)


class Wrapped:
    """A proof_gates_v2 score inside the core loop's gate: ready + 2 clean on 2 questions -> next answer confirms."""

    def __init__(self, name: str):
        self.s = PS.make_score(name)
        self.s.reset()
        self.clean, self.qs, self.armed = 0, set(), False

    def step(self, e: D.Event, med) -> bool:
        if self.armed:  # this answer is the confirm question
            ok = bool(e.y) and not e.hint
            self.s.update(_sig(PS.Signal, e, "confirm", med))
            self.armed = False
            if ok:
                return True
        else:
            self.s.update(_sig(PS.Signal, e, "practice", med))
            if e.y and not e.hint:
                self.clean += 1
                self.qs.add(e.question)
        self.armed = self.s.ready() and self.clean >= 2 and len(self.qs) >= 2
        return False


class Core:
    """The core loop's own MasteryScore, used exactly as core.apply_answer does (practice update; confirm gate)."""

    def __init__(self, cut: float):
        self.m = CM.MasteryScore(cut=cut)
        self.armed = False

    def step(self, e: D.Event, med) -> bool:
        if self.armed:
            self.armed = False
            if self.m.on_confirm(_sig(CM.Signal, e, "confirm", med)):
                return True
        else:
            self.m.update(_sig(CM.Signal, e, "practice", med))
        self.armed = self.m.wants_confirm()
        return False


class Gate:
    def __init__(self, gate):
        self.g, self.resp = gate, []

    def step(self, e: D.Event, med) -> bool:
        item = ProofItem(e.question, e.question, "mcq", e.n_options, D.AUTHORED_TO_10[e.authored])
        self.resp.append(ProofResponse(item, bool(e.y), True, e.hint, False))
        if e.hint:
            return False
        return self.g.decide(self.resp).status == "CERTIFY"


class Streak:
    def __init__(self, k=3):
        self.k, self.run = k, 0

    def step(self, e, med) -> bool:
        self.run = self.run + 1 if e.y else 0
        return self.run >= self.k


class BktRule:
    def __init__(self, bkt: X.BKT, cut=0.95):
        self.b, self.s, self.cut = bkt, bkt.new_skill(None), cut

    def step(self, e, med) -> bool:
        self.b.observe(self.s, 0, 0, e.y)
        return self.s[0] >= self.cut


class LktRule:
    """Shares the learner-wide state with the student's other skills (passed in)."""

    def __init__(self, model: X.Logistic, g: X.LearnerState, cut=0.80):
        self.m, self.g, self.sk, self.cut = model, g, X.SkillCounts(), cut

    def step(self, e, med) -> bool:
        self.sk.observe(e.y)
        return self.m.predict_g(self.sk, self.g, 0.0, 0.0) >= self.cut


def make(name, bkt, lkt, g):
    if name == "core_s2_070":
        return Core(0.70)
    if name == "core_s2_080":
        return Core(0.80)
    if name in ("s1_beta", "s2_elo", "s3_bkt", "s4_grid"):
        return Wrapped({"s1_beta": "signal_beta", "s2_elo": "signal_elo", "s3_bkt": "signal_bkt",
                        "s4_grid": "signal_grid"}[name])
    if name == "gate_structural_3of3":
        return Gate(G.StructuralGate(3, 3, require_distinct_families=True, n_max=10_000))
    if name == "gate_bayes_1pl_t08":
        return Gate(G.BayesGrid1PL(0.8, guess=True))
    if name == "gate_sprt":
        return Gate(G.SPRT1PL())
    if name == "gate_proof_only_elo":
        return Gate(G.ProofOnlyElo())
    if name == "three_in_a_row":
        return Streak(3)
    if name == "bkt_095":
        return BktRule(bkt)
    if name == "lkt_080":
        return LktRule(lkt, g)
    raise KeyError(name)


_D: D.Data | None = None


def _init():
    global _D
    _D = D.load()


def job(split: str) -> dict:
    t0 = time.time()
    d = _D
    train, test = D.splits(d)[split]
    b_cal, _, c_of = item_params(d, train)
    bkt = fit_bkt([[e.y for e in v] for v in D.streams(d.events, train).values()])
    xs, ys, cs = design(by_student(d.events, train), b_cal, c_of, X.lkt_features)
    lkt = X.Logistic("lkt", X.lkt_features, X.fit_logistic(xs, ys, cs))
    rows = []  # one per (rule, stream): student, n answers, proof index or -1, outcomes, skill
    seqs = []  # (student, skill, answers) for the matched reference
    for sid, evs in by_student(d.events, test).items():
        g = X.LearnerState()
        per_skill: dict[str, list[D.Event]] = defaultdict(list)
        rules: dict[str, dict] = {}
        for ans in answers_of(evs):
            for e in ans:
                per_skill[e.skill].append(e)
                r = rules.setdefault(e.skill, {n: make(n, bkt, lkt, g) for n in RULES})
                for n in RULES:
                    rule = r[n]
                    if rule is None:
                        continue
                    if rule.step(e, d.median_s):
                        r[n] = None
                        r[n + "@"] = len(per_skill[e.skill]) - 1
            g.observe(b_cal[ans[0].question], c_of[ans[0].question], ans[0].y)  # once per answer
        for sk, seq in per_skill.items():
            r = rules[sk]
            for n in RULES:
                at = r.get(n + "@", -1)
                nxt = [x.y for x in seq[at + 1 : at + 1 + NEXT_K]] if at >= 0 else []
                later = [x.y for x in seq[at + 1 :] if x.at.date() > seq[at].at.date()] if at >= 0 else []
                rows.append((n, sid, len(seq), at, sum(nxt), len(nxt), later[0] if later else -1, sk))
            seqs.append((sid, sk, [x.y for x in seq]))
    return {"split": split, "rows": rows, "seqs": seqs, "seconds": round(time.time() - t0, 1)}


def matched_reference(rule_rows: list, seqs: dict) -> float:
    """Next-3 accuracy of streams NOT yet proven by this rule, at the same answer positions where it proved others.

    For every proof at position t, the reference is the mean next-3 accuracy over all streams still unproven at t
    (their own proof later or never) that have answers after t. Weighted like the proofs, so `lift` = held_up minus
    this compares proven and unproven students at the same point in practice."""
    at_of = {(r[1], r[7]): r[3] for r in rule_rows}
    pool: dict[int, list[float]] = defaultdict(list)
    for key, ys in seqs.items():
        p = at_of.get(key, -1)
        for t in range(len(ys) - 1):
            if p >= 0 and p <= t:
                break
            nxt = ys[t + 1 : t + 1 + NEXT_K]
            pool[t].append(sum(nxt) / len(nxt))
    means = {t: float(np.mean(v)) for t, v in pool.items() if v}
    w = [means[r[3]] for r in rule_rows if r[3] >= 0 and r[5] >= 1 and r[3] in means]
    return float(np.mean(w)) if w else float("nan")


def summarise(rows: list, seqs: dict) -> dict:
    out = {}
    rng = np.random.default_rng(20261206)
    by_rule = defaultdict(list)
    for r in rows:
        by_rule[r[0]].append(r)
    for n, rs in by_rule.items():
        long = [r for r in rs if r[2] >= 4]
        proofs = [r for r in rs if r[3] >= 0]
        with_next = [r for r in proofs if r[5] >= 1]
        hits = sum(r[4] for r in with_next)
        tot = sum(r[5] for r in with_next)
        two = [r for r in proofs if r[5] >= 2]
        false_ = [r for r in two if r[4] / r[5] < 0.5]
        later = [r[6] for r in proofs if r[6] >= 0]
        # student bootstrap for held_up
        studs = sorted({r[1] for r in with_next})
        idx = {s: i for i, s in enumerate(studs)}
        h = np.zeros(len(studs))
        t = np.zeros(len(studs))
        for r in with_next:
            h[idx[r[1]]] += r[4]
            t[idx[r[1]]] += r[5]
        if studs:
            dr = rng.integers(0, len(studs), (2000, len(studs)))
            bs = h[dr].sum(1) / np.maximum(t[dr].sum(1), 1)
            lo, hi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
        else:
            lo = hi = float("nan")
        out[n] = {
            "proofs": len(proofs),
            "coverage_streams_ge4": sum(1 for r in long if r[3] >= 0) / max(1, len(long)),
            "answers_to_proof_median": float(np.median([r[3] + 1 for r in proofs])) if proofs else float("nan"),
            "answers_to_proof_mean": float(np.mean([r[3] + 1 for r in proofs])) if proofs else float("nan"),
            "held_up": hits / tot if tot else float("nan"), "held_up_lo": lo, "held_up_hi": hi,
            "unproven_same_point": matched_reference(rs, seqs),
            "next_answers": tot,
            "likely_false": len(false_) / len(two) if two else float("nan"), "proofs_with_2_next": len(two),
            "later_day": float(np.mean(later)) if later else float("nan"), "later_day_n": len(later),
        }
    for n in list(out):
        out[n]["lift"] = out[n]["held_up"] - out[n]["unproven_same_point"]
    return out


def write_md(s: dict, path: Path, meta: dict) -> None:
    L = ["# Mastery rules on DBE-KT22 (generated by mastery_rules.py; read README.md for what it means)\n",
         f"Test students pooled over the 5 folds. Overall first-try accuracy: {meta['base_rate']:.3f}. "
         f"Streams: {meta['streams']} (student x skill), {meta['streams_ge4']} with 4+ answers.\n",
         "| rule | what it is | proofs | coverage (streams 4+) | answers to proof (median / mean) "
         "| held up: next 3 right [95% CI] "
         "| unproven at same point | lift | likely false (<50% of next 3) | later-day right |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    order = sorted(s, key=lambda n: -(s[n]["lift"] if s[n]["lift"] == s[n]["lift"] else -9))
    for n in order:
        r = s[n]
        L.append(f"| {n} | {RULES[n]} | {r['proofs']} | {r['coverage_streams_ge4']:.1%} | "
                 f"{r['answers_to_proof_median']:.0f} / {r['answers_to_proof_mean']:.1f} | "
                 f"{r['held_up']:.3f} [{r['held_up_lo']:.3f}, {r['held_up_hi']:.3f}] (n={r['next_answers']}) | "
                 f"{r['unproven_same_point']:.3f} | {r['lift']:+.3f} | "
                 f"{r['likely_false']:.1%} (of {r['proofs_with_2_next']}) | "
                 f"{r['later_day']:.3f} (n={r['later_day_n']}) |")
    path.write_text("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args(argv)
    t0 = time.time()
    d = D.load()
    with Pool(a.workers, initializer=_init) as pool:
        res = list(pool.imap_unordered(job, CV))
    rows = [r for x in res for r in x["rows"]]
    seqs = {(sid, sk): ys for x in res for sid, sk, ys in x["seqs"]}
    s = summarise(rows, seqs)
    streams = [r for r in rows if r[0] == "three_in_a_row"]
    meta = {"base_rate": float(np.mean([e.y for e in d.events])), "streams": len(streams),
            "streams_ge4": sum(1 for r in streams if r[2] >= 4), "minutes": round((time.time() - t0) / 60, 1),
            "seconds_per_fold": {x["split"]: x["seconds"] for x in res}}
    OUT.mkdir(exist_ok=True)
    (OUT / "mastery.json").write_text(json.dumps({"rules": s, "meta": meta, "descriptions": RULES}, indent=1))
    write_md(s, OUT / "MASTERY.md", meta)
    print("done", meta["minutes"], "min")


if __name__ == "__main__":
    main()
