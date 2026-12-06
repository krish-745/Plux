"""B1PL: Bayesian 1PL mastery on the core loop's IRT scale, reading every answer signal (DBE-KT22 test).

The question picker (core_loop_final) is IRT: P(right) = c + (1 - c) * sigmoid(theta - b), with b from the calibrated
bank and c the guessing floor. B1PL keeps a posterior over the same theta for one (student, skill), on a grid, so
mastery and question picking speak the same language.

Each answer updates the posterior with a graded credit y in [0, 1] and a weight w (fractional likelihood):

| signal | effect |
| --- | --- |
| right, first try, no help | y = 1 |
| hints before answering | y *= hint_factor ** n (a worked-step hint counts as 2); the count matters, not just "any" |
| attempts | right only after k tries: y *= retry_factor ** (k - 1) |
| revealed the answer | y = 0, w = w_reveal |
| answer changed before submitting | y *= change_factor (a hesitant right answer) |
| resources opened on the topic since the last answer | y *= resource_factor (the answer was helped); reading alone
  adds no mastery: the PS separates "completed" from "demonstrated proficiency" |
| time | only once the question has >= min_time_n right first tries to learn its usual time (median): very slow
  (> slow_ratio x usual) y *= t_slow; very fast on MCQ (< rapid_ratio x usual) w *= w_rapid. Before that, ignored |
| question seen before | w *= w_repeat |
| repeated misses | 2+ misses in a row: w *= m_rep |
| forgetting | the posterior relaxes to the prior with a half-life of half_life_days |

Proof: the posterior says, with probability >= tau, that the student gets a typical question of this skill (the
median b of its questions) right with probability >= target. Then the core loop's gate: 2 clean right answers on 2
different questions, and the next question is the confirm (right, first try, unaided).

DBE-KT22 has hints as yes/no only, no attempts, no reveals and no resource log, so those parts are covered by the
unit tests (tests/test_bayes1pl.py) and not by data here.

Run: .venv/bin/python -m experiments.kt_real_data.bayes1pl [--workers 5]
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from . import data as D
from . import mastery_rules as MR
from .predict import answers_of, by_student, item_params

OUT = Path(__file__).parent / "results"

PARAMS = {
    "grid_lo": -5.0, "grid_hi": 6.0, "grid_n": 221, "prior_mu": 0.0, "prior_sd": 1.5,
    "target": 0.70, "tau": 0.90,
    "hint_factor": 0.7, "retry_factor": 0.5, "retry_factor_long": 0.85, "tau_adv": 0.90,
    "w_reveal": 0.5, "resource_factor": 0.8, "change_factor": 0.85,
    "min_time_n": 5, "slow_ratio": 2.0, "t_slow": 0.85, "rapid_ratio": 0.2, "w_rapid": 0.5,
    "hard_passes": 2, "timed_passes": 1,
    "w_repeat": 0.5, "m_rep": 1.25, "half_life_days": 30.0,
    "use_hints": True, "use_attempts": True, "use_resources": True, "use_changes": True, "use_time": True,
    "use_difficulty": True,
    "use_repeat_miss": True, "use_forgetting": True,
}


@dataclass(frozen=True)
class Answer:
    at: datetime
    item_id: str
    b: float  # calibrated IRT difficulty (logit), as the picker uses
    c: float  # guessing floor
    first_correct: bool
    final_correct: bool
    attempts: int = 1
    n_hints: int = 0
    step_hints: int = 0  # how many of the hints were worked steps
    revealed: bool = False
    resources_since_last: int = 0  # lessons/worked examples opened on this skill before this answer (not solution
    # reviews of earlier answers)
    answer_changed: bool = False  # changed the selected option before submitting
    timed: bool = False  # answered in a timed test, mock or mixed (interleaved) set
    seconds: float | None = None
    expected_seconds: float | None = None  # learned median for this question; None until it has enough data
    mcq: bool = True
    long_answer: bool = False  # code or long answer: several tries are normal, time varies with the approach


def credit(a: Answer, first_exposure: bool, miss_streak: int, p: dict) -> tuple[float, float]:
    if a.revealed:
        return 0.0, p["w_reveal"]
    w = 1.0
    if not a.final_correct:
        y = 0.0
    else:
        y = 1.0
        if p["use_hints"] and a.n_hints:
            y *= p["hint_factor"] ** (a.n_hints + a.step_hints)
        if p["use_attempts"] and (not a.first_correct or a.attempts > 1):
            f = p["retry_factor_long"] if a.long_answer else p["retry_factor"]
            y *= f ** max(1, a.attempts - 1)
        if p["use_resources"] and a.resources_since_last:
            y *= p["resource_factor"]
        if p["use_changes"] and a.answer_changed:
            y *= p["change_factor"]
        if p["use_time"] and not a.long_answer and a.seconds is not None and a.expected_seconds:
            r = a.seconds / a.expected_seconds
            if r > p["slow_ratio"]:
                y *= p["t_slow"]
            elif y == 1.0 and a.mcq and r < p["rapid_ratio"]:
                w *= p["w_rapid"]
    if not first_exposure:
        w *= p["w_repeat"]
    if p["use_repeat_miss"] and not a.first_correct and miss_streak + 1 >= 2:
        w *= p["m_rep"]
    return y, w


def _sig(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -35.0, 35.0)))


class Bayes1PL:
    """Posterior over theta for one (student, skill), plus the core loop's proof gate."""

    def __init__(self, b_ref: float, params: dict | None = None, b_hard: float | None = None):
        self.p = {**PARAMS, **(params or {})}
        p = self.p
        self.grid = np.linspace(p["grid_lo"], p["grid_hi"], int(p["grid_n"]))
        lp = -0.5 * ((self.grid - p["prior_mu"]) / p["prior_sd"]) ** 2
        self.prior = np.exp(lp - lp.max())
        self.prior /= self.prior.sum()
        self.post = self.prior.copy()
        self.b_ref = b_ref if p["use_difficulty"] else 0.0
        self.last: datetime | None = None
        self.seen: set[str] = set()
        self.miss_streak = 0
        self.clean = 0
        self.clean_items: set[str] = set()
        # Advanced: the same posterior, judged against a hard question of the skill (b_hard), plus hard passes
        self.b_hard = b_hard
        self.hard_items: set[str] = set()
        self.timed_hard: set[str] = set()

    def update(self, a: Answer) -> None:
        p = self.p
        if p["use_forgetting"] and self.last is not None:
            days = max(0.0, (a.at - self.last).total_seconds() / 86400)
            f = 0.5 ** (days / p["half_life_days"])
            self.post = f * self.post + (1 - f) * self.prior
        self.last = a.at
        y, w = credit(a, a.item_id not in self.seen, self.miss_streak, p)
        b = a.b if p["use_difficulty"] else 0.0
        pr = a.c + (1 - a.c) * _sig(self.grid - b)
        ll = w * (y * np.log(pr) + (1 - y) * np.log1p(-pr))
        lp = np.log(np.maximum(self.post, 1e-300)) + ll
        self.post = np.exp(lp - lp.max())
        self.post /= self.post.sum()
        self.seen.add(a.item_id)
        self.miss_streak = self.miss_streak + 1 if not a.first_correct else 0
        if self._unaided_right(a):
            self.clean += 1
            self.clean_items.add(a.item_id)
            if self.b_hard is not None and a.b >= self.b_hard:
                self.hard_items.add(a.item_id)
                if a.timed:
                    self.timed_hard.add(a.item_id)

    @staticmethod
    def _unaided_right(a: Answer) -> bool:
        return (a.first_correct and a.attempts == 1 and not a.n_hints and not a.revealed
                and not a.resources_since_last)

    def p_mastered(self, b: float | None = None) -> float:
        """P(the student gets a typical question of this skill (or one of difficulty b) right with prob >= target)."""
        cut = (self.b_ref if b is None else b) + math.log(self.p["target"] / (1 - self.p["target"]))
        return float(self.post[self.grid >= cut].sum())

    def advanced_ready(self, need_timed: bool = True) -> bool:
        """Advanced proven (call once proven): confident on a HARD question of the skill, 2 different hard questions
        right unaided, and (in the app) at least one of them timed, mock or mixed, as v2-final's Advanced rule."""
        if self.b_hard is None:
            return False
        tau = max(self.p["tau"], self.p["tau_adv"])
        return (self.p_mastered(self.b_hard) >= tau and len(self.hard_items) >= self.p["hard_passes"]
                and (not need_timed or len(self.timed_hard) >= self.p["timed_passes"]))

    def ready(self) -> bool:
        return self.p_mastered() >= self.p["tau"]

    def wants_confirm(self) -> bool:
        return self.ready() and self.clean >= 2 and len(self.clean_items) >= 2

    def on_confirm(self, a: Answer) -> bool:
        gate = self.wants_confirm()
        self.update(a)
        return gate and self._unaided_right(a)


# ---------------------------------------------------------------- DBE-KT22 replay (same streams as mastery_rules)
class Rule:
    def __init__(self, b_ref: float, b_cal: dict, c_of: dict, exp_s: dict, params: dict):
        self.m = Bayes1PL(b_ref, params)
        self.b, self.c, self.exp = b_cal, c_of, exp_s
        self.armed = False

    def step(self, e: D.Event, _med) -> bool:
        a = Answer(at=e.at, item_id=e.question, b=self.b[e.question], c=self.c[e.question], first_correct=bool(e.y),
                   final_correct=bool(e.y), n_hints=1 if e.hint else 0, seconds=e.seconds,
                   expected_seconds=self.exp.get(e.question))
        if self.armed:
            self.armed = False
            if self.m.on_confirm(a):
                return True
        else:
            self.m.update(a)
        self.armed = self.m.wants_confirm()
        return False


def variants():
    out = {}
    for tau in (0.80, 0.90, 0.95):
        out[f"b1pl_tau{tau:.2f}"] = (f"B1PL, P(mastered) >= {tau}, every signal", {"tau": tau})
    out["b1pl_tau0.90_rw"] = ("B1PL, tau 0.90, right/wrong + difficulty only",
                              {"tau": 0.90, "use_hints": False, "use_time": False, "use_repeat_miss": False})
    out["b1pl_tau0.90_no_hints"] = ("B1PL, tau 0.90, hints off", {"tau": 0.90, "use_hints": False})
    out["b1pl_tau0.90_no_time"] = ("B1PL, tau 0.90, time off", {"tau": 0.90, "use_time": False})
    out["b1pl_tau0.90_no_difficulty"] = ("B1PL, tau 0.90, difficulty off", {"tau": 0.90, "use_difficulty": False})
    out["b1pl_tau0.80_authored_b"] = ("B1PL, tau 0.80, authored difficulty only (no calibration: a new bank)",
                                      {"tau": 0.80, "b_source": "seed"})
    out["b1pl_tau0.90_authored_b"] = ("B1PL, tau 0.90, authored difficulty only (no calibration: a new bank)",
                                      {"tau": 0.90, "b_source": "seed"})
    out["b1pl_tau0.90_target0.80"] = ("B1PL, tau 0.90, target 80% on a typical question", {"tau": 0.90,
                                                                                            "target": 0.80})
    return out


VARIANTS = variants()
S2_REF = {"s2_bar0.75": ("S2, bar 0.75 (core loop today)", 0.75), "s2_bar0.80": ("S2, bar 0.80", 0.80)}

_D: D.Data | None = None


def _init():
    global _D
    _D = D.load()


def learned_times(d: D.Data, train: set[str], n_min: int) -> dict[str, float]:
    s = defaultdict(list)
    for e in d.events:
        if e.student in train and e.y and e.seconds:
            s[e.question].append(e.seconds)
    return {q: statistics.median(v) for q, v in s.items() if len(v) >= n_min}


def job(split: str) -> dict:
    t0 = time.time()
    d = _D
    train, test = D.splits(d)[split]
    b_cal, b_seed, c_of = item_params(d, train)
    exp_s = learned_times(d, train, PARAMS["min_time_n"])
    qs_of = defaultdict(set)
    for e in d.events:
        qs_of[e.skill].add(e.question)
    b_ref = {src: {sk: float(np.median([bb[q] for q in qs])) for sk, qs in qs_of.items()}
             for src, bb in (("cal", b_cal), ("seed", b_seed))}
    b_of = {"cal": b_cal, "seed": b_seed}
    names = list(VARIANTS) + list(S2_REF)
    rows, seqs = [], []
    for sid, evs in by_student(d.events, test).items():
        per_skill: dict[str, list[D.Event]] = defaultdict(list)
        rules: dict[str, dict] = {}
        for ans in answers_of(evs):
            for e in ans:
                per_skill[e.skill].append(e)
                r = rules.setdefault(e.skill, {
                    **{n: Rule(b_ref[_src(n)][e.skill], b_of[_src(n)], c_of, exp_s, VARIANTS[n][1])
                       for n in VARIANTS},
                    **{n: _S2(bar) for n, (_, bar) in S2_REF.items()}})
                for n in names:
                    if r[n] is not None and r[n].step(e, d.median_s):
                        r[n] = None
                        r[n + "@"] = len(per_skill[e.skill]) - 1
        for sk, seq in per_skill.items():
            r = rules[sk]
            for n in names:
                at = r.get(n + "@", -1)
                nxt = [x.y for x in seq[at + 1: at + 1 + MR.NEXT_K]] if at >= 0 else []
                later = [x.y for x in seq[at + 1:] if x.at.date() > seq[at].at.date()] if at >= 0 else []
                rows.append((n, sid, len(seq), at, sum(nxt), len(nxt), later[0] if later else -1, sk))
            seqs.append((sid, sk, [x.y for x in seq]))
    return {"rows": rows, "seqs": seqs, "seconds": round(time.time() - t0, 1),
            "timed_items": len(exp_s), "items": len(b_cal)}


def _src(name: str) -> str:
    return VARIANTS[name][1].get("b_source", "cal")


def _S2(bar):
    from . import mastery_signals as MS

    return MS.S2(bar)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args(argv)
    t0 = time.time()
    with Pool(a.workers, initializer=_init) as pool:
        res = list(pool.imap_unordered(job, MR.CV))
    rows = [r for x in res for r in x["rows"]]
    seqs = {(sid, sk): ys for x in res for sid, sk, ys in x["seqs"]}
    s = MR.summarise(rows, seqs)
    descr = {**{n: v[0] for n, v in VARIANTS.items()}, **{n: v[0] for n, v in S2_REF.items()}}
    f = lambda v, fmt: format(v, fmt) if isinstance(v, float) and math.isfinite(v) else "n/a"  # noqa: E731
    L = ["# B1PL (Bayesian 1PL on the IRT scale, every signal) vs S2 on DBE-KT22 (generated by bayes1pl.py)", "",
         "Same streams, outcomes and summary as MASTERY.md. Held up = share right of the next 3 answers on the skill "
         "after the proof; unproven = the same for streams not yet proven at that point; likely false = proofs "
         "followed by under half right. Expected times learned from the training fold for questions with 5+ right "
         f"answers ({res[0]['timed_items']} of {res[0]['items']} questions in fold 0).", "",
         "| rule | proofs | coverage (streams 4+) | median answers | held up [95% CI] | unproven | lift | likely false "
         "| later day |", "|---|---|---|---|---|---|---|---|---|"]
    for n in list(S2_REF) + list(VARIANTS):
        r = s[n]
        L.append(f"| {descr[n]} | {r['proofs']} | {f(r['coverage_streams_ge4'], '.1%')} | "
                 f"{f(r['answers_to_proof_median'], '.0f')} | {f(r['held_up'], '.3f')} [{f(r['held_up_lo'], '.3f')}, "
                 f"{f(r['held_up_hi'], '.3f')}] | {f(r['unproven_same_point'], '.3f')} | {f(r['lift'], '+.3f')} | "
                 f"{f(r['likely_false'], '.1%')} | {f(r['later_day'], '.3f')} |")
    OUT.mkdir(exist_ok=True)
    (OUT / "BAYES1PL.md").write_text("\n".join(L) + "\n")
    (OUT / "bayes1pl.json").write_text(json.dumps(
        {n: {k: (v if not isinstance(v, float) or math.isfinite(v) else None) for k, v in s[n].items()} for n in s},
        indent=1))
    print("\n".join(L[4:]))
    print("done", round((time.time() - t0) / 60, 1), "min")


if __name__ == "__main__":
    main()
