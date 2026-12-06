"""Shared mastery benchmark: one event format, every mastery rule, and the scoring used on every dataset.

A dataset loader (codebench.py, kddcup.py, ednet.py, dbe.py) returns a `Dataset`: practice streams per
(student, topic) as `Ev` records with every signal the source has, plus, where the source has one, an independent
check per (student, topic) and an Advanced check. `run()` replays every rule over every stream, fold by fold
(item difficulty, expected times and the BKT fit come from the other folds' students), and scores them three ways:

1. held up (every dataset): share right of the next 3 practice answers on new questions after the proof, against
   streams not yet proven at the same answer (kt_real_data/mastery_rules.summarise, unchanged);
2. the check (datasets with one): exam pass rate (score >= 0.70) when proven vs not, within topic; false proofs;
   missed masters; AUC of the end score (kt_real_data/forget_se style);
3. Advanced (datasets with an Advanced check or hard questions): does Advanced proven predict the harder outcome
   better than Proven alone.

Rules: completed, 70% average, 3 right in a row, BKT 0.95, S2 (core loop today) at 0.75 and 0.80, B1PL
(kt_real_data/bayes1pl.py) at tau 0.80 and 0.90 with every signal, right/wrong only, and one signal off at a time.
"""

from __future__ import annotations

import hashlib
import math
import multiprocessing as mp
import os
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

from experiments.core_loop_final import mastery as CM
from experiments.core_loop_final.items import ItemConfig
from experiments.knowledge_tracing_study.xes3g5m_coldstart import models as X
from experiments.knowledge_tracing_study.xes3g5m_coldstart.run import calibrate
from experiments.kt_real_data import bayes1pl as B
from experiments.kt_real_data import mastery_rules as MR
from experiments.kt_real_data.predict import fit_bkt

N_FOLDS = 5
PASS = 0.70  # the PS's example bar: 70%+ on the problem sets
ICFG = ItemConfig()


# ---------------------------------------------------------------- the contract
@dataclass(frozen=True)
class Ev:
    """One practice answer by one student on one topic. Leave a signal at its default when the source lacks it."""

    student: str
    topic: str
    item: str
    at: datetime
    first_correct: bool
    final_correct: bool | None = None  # None = same as first_correct
    attempts: int = 1  # submissions until right (or until they stopped)
    n_hints: int = 0
    step_hints: int = 0  # how many of the hints were worked steps
    revealed: bool = False  # saw the answer / bottom-out hint
    resources_since_last: int = 0  # lectures, pages or explanations opened on this topic since the previous answer
    seconds: float | None = None  # time on the question
    answer_changed: bool = False
    timed: bool = False  # answered in a timed test, mock or mixed set
    n_options: int | None = None  # MCQ options; None = open answer (no guessing)
    hard: bool | None = None  # set by run() from calibrated difficulty; loaders leave it None
    long_answer: bool = False  # code or long answer (softer retry discount, no time signal in B1PL)
    difficulty: float | None = None  # authored 1-10 difficulty, if the data has one (S2 reads it, as the product does)

    @property
    def final(self) -> bool:
        return self.first_correct if self.final_correct is None else bool(self.final_correct)


@dataclass
class Dataset:
    name: str
    streams: dict[tuple[str, str], list[Ev]]  # time-ordered practice, BEFORE any check on that topic
    checks: dict[tuple[str, str], float] = field(default_factory=dict)  # independent check score in 0..1
    advanced_checks: dict[tuple[str, str], float] = field(default_factory=dict)  # harder check (e.g. final exam)
    signals: tuple[str, ...] = ()  # which Ev signals the source really has (for the report)
    notes: list[str] = field(default_factory=list)


def fold_of(student: str, name: str) -> int:
    return int(hashlib.sha256(f"{name}:{student}".encode()).hexdigest(), 16) % N_FOLDS


# ---------------------------------------------------------------- items, fitted on the training students
@dataclass
class Items:
    b: dict[str, float]
    c: dict[str, float]
    expected_s: dict[str, float]
    b_ref: dict[str, float]  # per topic: median b of its items
    b_hard: dict[str, float]  # per topic: 2/3 quantile of its items' b (hard band = top third)


def guess(ev: Ev) -> float:
    return 1.0 / ev.n_options if ev.n_options and ev.n_options >= 2 else 0.0


def fit_items(ds: Dataset, train: set[str]) -> Items:
    first: dict[tuple[str, str], Ev] = {}
    c, secs, topics = {}, defaultdict(list), defaultdict(set)
    for (sid, tp), evs in ds.streams.items():
        for e in evs:
            c[e.item] = guess(e)
            topics[tp].add(e.item)
            if sid in train:
                first.setdefault((sid, e.item), e)
                if e.first_correct and e.seconds and not e.n_hints:
                    secs[e.item].append(e.seconds)
    items = sorted(c)
    qi = {q: i for i, q in enumerate(items)}
    ev = list(first.values())
    b = np.zeros(len(items))
    if ev:
        u = np.array([e.student for e in ev])
        q = np.array([qi[e.item] for e in ev])
        y = np.array([float(e.first_correct) for e in ev])
        cc = np.array([c[e.item] for e in ev])
        _, b = calibrate(u, q, y, cc, len(items))
    bd = {it: float(b[qi[it]]) for it in items}
    exp = {it: statistics.median(v) for it, v in secs.items() if len(v) >= B.PARAMS["min_time_n"]}
    b_ref = {tp: float(np.median([bd[i] for i in its])) for tp, its in topics.items()}
    b_hard = {tp: float(np.quantile([bd[i] for i in its], 2 / 3)) for tp, its in topics.items()}
    return Items(bd, c, exp, b_ref, b_hard)


# ---------------------------------------------------------------- rules
def _to_answer(e: Ev, it: Items) -> B.Answer:
    return B.Answer(at=e.at, item_id=e.item, b=it.b.get(e.item, 0.0), c=it.c.get(e.item, 0.0),
                    first_correct=e.first_correct, final_correct=e.final, attempts=e.attempts, n_hints=e.n_hints,
                    step_hints=e.step_hints, revealed=e.revealed, resources_since_last=e.resources_since_last,
                    answer_changed=e.answer_changed, timed=e.timed, seconds=e.seconds,
                    expected_seconds=it.expected_s.get(e.item), mcq=bool(e.n_options),
                    long_answer=e.long_answer)


def _b_to_difficulty(b: float) -> float:
    """The calibrated logit back onto the core loop's authored 1-10 scale (inverse of items.to_b)."""
    return float(min(10.0, max(1.0, b * ICFG.diff_scale + ICFG.diff_mid)))


def _to_signal(e: Ev, it: Items, first_exposure: bool, kind: str) -> CM.Signal:
    exp = it.expected_s.get(e.item)
    return CM.Signal(at=e.at, kind=kind, item_id=e.item, family=e.item, fmt="mcq" if e.n_options else "open",
                     n_options=e.n_options,
                     difficulty=e.difficulty if e.difficulty is not None else _b_to_difficulty(it.b.get(e.item, 0.0)),
                     first_correct=e.first_correct, final_correct=e.final, attempts=e.attempts,
                     hints_before_first=e.n_hints, hint_kinds=("step",) if e.step_hints else
                     (("nudge",) if e.n_hints else ()), revealed=e.revealed,
                     active_ms=int(e.seconds * 1000) if e.seconds else None,
                     expected_ms=exp * 1000 if exp else None, first_exposure=first_exposure, quiz_score=None)


class Rule:
    """step(ev) -> True once, at the answer that proves the topic. `advanced_at` is set by B1PL rules."""

    advanced_at: int = -1

    def step(self, e: Ev, i: int) -> bool:
        raise NotImplementedError

    def end_score(self) -> float:
        return float("nan")


class Completed(Rule):
    """Answered at least `n` questions on the topic: the PS's "completed the course" side, never evidence of skill."""

    def __init__(self, n: int):
        self.n, self.k = n, 0

    def step(self, e, i):
        self.k += 1
        return self.k >= self.n


class Mean70(Rule):
    def __init__(self):
        self.s = []

    def step(self, e, i):
        self.s.append(float(e.first_correct))
        return len(self.s) >= 3 and sum(self.s) / len(self.s) >= PASS

    def end_score(self):
        return sum(self.s) / len(self.s) if self.s else float("nan")


class Streak(Rule):
    def __init__(self, k=3):
        self.k, self.run = k, 0

    def step(self, e, i):
        self.run = self.run + 1 if e.first_correct else 0
        return self.run >= self.k


class BktRule(Rule):
    def __init__(self, bkt: X.BKT, cut=0.95):
        self.b, self.s, self.cut = bkt, bkt.new_skill(None), cut

    def step(self, e, i):
        self.b.observe(self.s, 0, 0, int(e.first_correct))
        return self.s[0] >= self.cut

    def end_score(self):
        return self.s[0]


class S2Rule(Rule):
    """The core loop's MasteryScore, as core.apply_answer uses it: practice updates, then the next answer confirms."""

    def __init__(self, it: Items, bar: float):
        self.it = it
        self.m = CM.MasteryScore(params={**CM.S2_PARAMS_CUT_070, "bar": bar}, cut=round(bar - 0.05, 2))
        self.armed, self.seen = False, set()

    def step(self, e, i):
        first = e.item not in self.seen
        self.seen.add(e.item)
        if self.armed:
            self.armed = False
            if self.m.on_confirm(_to_signal(e, self.it, first, "confirm")):
                return True
        else:
            self.m.update(_to_signal(e, self.it, first, "practice"))
        self.armed = self.m.wants_confirm()
        return False

    def end_score(self):
        return self.m.score()


class B1PLRule(Rule):
    """B1PL with the core loop's gate (2 clean on 2 items, then an unaided confirm). After the proof it keeps
    updating and records the first answer at which Advanced proven holds."""

    def __init__(self, it: Items, topic: str, params: dict, need_timed: bool):
        self.it, self.need_timed = it, need_timed
        self.m = B.Bayes1PL(it.b_ref.get(topic, 0.0), params, b_hard=it.b_hard.get(topic))
        self.armed, self.proven = False, False
        self.advanced_at = -1

    def step(self, e, i):
        a = _to_answer(e, self.it)
        if self.proven:
            self.m.update(a)
            if self.advanced_at < 0 and self.m.advanced_ready(self.need_timed):
                self.advanced_at = i
            return False
        if self.armed:
            self.armed = False
            if self.m.on_confirm(a):
                self.proven = True
                return True
        else:
            self.m.update(a)
        self.armed = self.m.wants_confirm()
        return False

    def end_score(self):
        return self.m.p_mastered()


SIGNAL_SWITCHES = ("use_hints", "use_attempts", "use_time", "use_resources", "use_changes", "use_difficulty",
                   "use_repeat_miss", "use_forgetting")


def rule_specs(ds: Dataset) -> dict[str, str]:
    """name -> description. One-signal-off variants only for signals this dataset has."""
    out = {
        "completed": "Completed: answered as many questions as the median student (not a skill test)",
        "mean_70": "70%+ right so far, 3+ answers (the PS's example bar)",
        "streak_3": "3 right in a row",
        "bkt_095": "BKT P(known) >= 0.95",
        "s2_075": "S2 Signal-Elo, bar 0.75 (core loop today)",
        "s2_080": "S2 Signal-Elo, bar 0.80",
        "b1pl_080": "B1PL tau 0.80, every signal",
        "b1pl_090": "B1PL tau 0.90, every signal",
        "b1pl_080_rw": "B1PL tau 0.80, right/wrong + difficulty only",
    }
    have = set(ds.signals)
    for _sw, sig in (("use_hints", "hints"), ("use_attempts", "attempts"), ("use_time", "time"),
                    ("use_resources", "resources"), ("use_changes", "answer_changed")):
        if sig in have:
            out[f"b1pl_080_no_{sig}"] = f"B1PL tau 0.80, {sig} off"
    return out


def make_rule(name: str, ds: Dataset, it: Items, topic: str, bkt, completed_n: int) -> Rule:
    timed = "timed" in ds.signals
    if name == "completed":
        return Completed(completed_n)
    if name == "mean_70":
        return Mean70()
    if name == "streak_3":
        return Streak(3)
    if name == "bkt_095":
        return BktRule(bkt)
    if name.startswith("s2_"):
        return S2Rule(it, {"s2_075": 0.75, "s2_080": 0.80}[name])
    tau = 0.90 if name.startswith("b1pl_090") else 0.80
    params = {"tau": tau}
    if name.endswith("_rw"):
        params.update({k: False for k in SIGNAL_SWITCHES if k != "use_difficulty"})
    if "_no_" in name:
        sig = name.split("_no_")[1]
        params[{"hints": "use_hints", "attempts": "use_attempts", "time": "use_time", "resources": "use_resources",
                "answer_changed": "use_changes"}[sig]] = False
    return B1PLRule(it, topic, params, need_timed=timed)


# ---------------------------------------------------------------- run
def run(ds: Dataset) -> dict:
    """Replay every rule on every stream, fold by fold. Returns rows for the three scorers."""
    names = list(rule_specs(ds))
    students = sorted({s for s, _ in ds.streams})
    lens = defaultdict(list)
    for (_, tp), evs in ds.streams.items():
        lens[tp].append(len(evs))
    completed_n = {tp: max(1, int(statistics.median(v))) for tp, v in lens.items()}
    global _DS
    _DS = ds
    args = [(f, names, students, completed_n) for f in range(N_FOLDS)]
    if os.environ.get("BENCH_SERIAL"):
        parts = [_run_fold(*a) for a in args]
    else:
        with mp.get_context("fork").Pool(N_FOLDS) as pool:
            parts = pool.starmap(_run_fold, args)
    out = {"held": [], "check": [], "adv": [], "conts": [], "seqs": {}, "names": names}
    for p in parts:
        for k in ("held", "check", "adv", "conts"):
            out[k].extend(p[k])
        out["seqs"].update(p["seqs"])
    return out


_DS: Dataset | None = None


def _run_fold(f: int, names: list, students: list, completed_n: dict) -> dict:
    """One fold: fit on the other folds' students, replay every rule on this fold's streams."""
    ds = _DS
    held_rows, check_rows, adv_rows, conts, seqs = [], [], [], [], {}
    test = {s for s in students if fold_of(s, ds.name) == f}
    train = set(students) - test
    it = fit_items(ds, train)
    bkt = fit_bkt([[int(e.first_correct) for e in evs] for (s, _), evs in ds.streams.items() if s in train])
    for (sid, tp), evs in ds.streams.items():
        if sid not in test:
            continue
        ys = [int(e.first_correct) for e in evs]
        seqs[(sid, tp)] = ys
        hard = [it.b.get(e.item, 0.0) >= it.b_hard.get(tp, 0.0) for e in evs]
        for n in names:
            r = make_rule(n, ds, it, tp, bkt, completed_n[tp])
            at = -1
            for i, e in enumerate(evs):
                if at < 0:
                    if r.step(e, i):
                        at = i
                elif isinstance(r, B1PLRule):
                    r.step(e, i)
                else:
                    break
            # 1. held up: next 3 answers on questions not seen before in this stream
            seen = {e.item for e in evs[: at + 1]} if at >= 0 else set()
            nxt = [int(e.first_correct) for e in evs[at + 1:] if e.item not in seen][: MR.NEXT_K] if at >= 0 else []
            later = ([int(e.first_correct) for e in evs[at + 1:] if e.at.date() > evs[at].at.date()]
                     if at >= 0 else [])
            held_rows.append((n, sid, len(evs), at, sum(nxt), len(nxt), later[0] if later else -1, tp))
            # 2. the check
            if (sid, tp) in ds.checks:
                check_rows.append((n, sid, tp, at, len(evs), int(ds.checks[(sid, tp)] >= PASS)))
                if n in ("mean_70", "bkt_095", "s2_075", "b1pl_080", "b1pl_080_rw"):
                    conts.append((n, sid, tp, ds.checks[(sid, tp)], r.end_score()))
            # 3. Advanced (B1PL only): the advanced check, else the next 3 hard practice answers
            if isinstance(r, B1PLRule) and at >= 0:
                adv = r.advanced_at
                point = adv if adv >= 0 else at
                hard_next = [int(e.first_correct) for e, h in zip(evs[point + 1:], hard[point + 1:], strict=True)
                             if h][: MR.NEXT_K]
                adv_rows.append((n, sid, tp, adv >= 0, ds.advanced_checks.get((sid, tp)), sum(hard_next),
                                 len(hard_next)))
    return {"held": held_rows, "check": check_rows, "adv": adv_rows, "conts": conts, "seqs": seqs}


# ---------------------------------------------------------------- scoring
def _boot(rng, groups: dict, stat, B_=1000):
    keys = list(groups)
    vals = []
    for _ in range(B_):
        pick = rng.integers(0, len(keys), len(keys))
        rows = [r for j in pick for r in groups[keys[j]]]
        v = stat(rows)
        if v is not None and math.isfinite(v):
            vals.append(v)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else (math.nan, math.nan)


def score_check(rows: list) -> dict:
    """rows: (name, sid, topic, proof_at, n, passed). Within-topic lift weighted by proofs; false proofs; missed."""
    rng = np.random.default_rng(20261206)
    out = {}
    by = defaultdict(list)
    for r in rows:
        by[r[0]].append(r)

    def stats(rs):
        pr = [r for r in rs if r[3] >= 0]
        un = [r for r in rs if r[3] < 0]
        ps = [r for r in rs if r[5] == 1]
        num = den = 0.0
        for tp in {r[2] for r in rs}:
            a = [r[5] for r in pr if r[2] == tp]
            b = [r[5] for r in un if r[2] == tp]
            if a and b:
                num += len(a) * (np.mean(a) - np.mean(b))
                den += len(a)
        return {"pairs": len(rs), "coverage": len(pr) / len(rs) if rs else math.nan,
                "pass_if_proven": float(np.mean([r[5] for r in pr])) if pr else math.nan,
                "pass_if_unproven": float(np.mean([r[5] for r in un])) if un else math.nan,
                "false_proof": float(1 - np.mean([r[5] for r in pr])) if pr else math.nan,
                "missed_masters": float(1 - np.mean([r[3] >= 0 for r in ps])) if ps else math.nan,
                "lift": num / den if den else math.nan}

    for n, rs in by.items():
        s = stats(rs)
        g = defaultdict(list)
        for r in rs:
            g[r[1]].append(r)
        s["false_proof_ci"] = _boot(rng, g, lambda x: stats(x)["false_proof"])
        s["lift_ci"] = _boot(rng, g, lambda x: stats(x)["lift"])
        out[n] = s
    return out


def auc_within_topic(conts: list, name: str) -> float:
    tot = w = 0.0
    by = defaultdict(list)
    for n, _sid, tp, chk, sc in conts:
        if n == name and math.isfinite(sc):
            by[tp].append((chk >= PASS, sc))
    for v in by.values():
        pos = [s for p, s in v if p]
        neg = [s for p, s in v if not p]
        if pos and neg:
            tot += sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
            w += len(pos) * len(neg)
    return tot / w if w else math.nan


def score_advanced(rows: list) -> dict:
    """rows: (name, sid, topic, is_advanced, advanced_check or None, hard_hits, hard_n). Advanced vs proven-only."""
    out = {}
    by = defaultdict(list)
    for r in rows:
        by[r[0]].append(r)
    for n, rs in by.items():
        adv = [r for r in rs if r[3]]
        pro = [r for r in rs if not r[3]]
        d = {"proven": len(rs), "advanced": len(adv), "advanced_share": len(adv) / len(rs) if rs else math.nan}
        for lab, grp in (("adv", adv), ("pro", pro)):
            hh, hn = sum(r[5] for r in grp), sum(r[6] for r in grp)
            d[f"hard_next_{lab}"] = hh / hn if hn else math.nan
            d[f"hard_next_n_{lab}"] = hn
            ck = [r[4] for r in grp if r[4] is not None]
            d[f"adv_check_pass_{lab}"] = float(np.mean([c >= PASS for c in ck])) if ck else math.nan
            d[f"adv_check_mean_{lab}"] = float(np.mean(ck)) if ck else math.nan
            d[f"adv_check_n_{lab}"] = len(ck)
        out[n] = d
    return out


def report(ds: Dataset, res: dict) -> tuple[str, dict]:
    """Markdown tables and a JSON summary for one dataset."""
    descr = rule_specs(ds)
    f = lambda v, fmt: format(v, fmt) if isinstance(v, float) and math.isfinite(v) else "n/a"  # noqa: E731
    held = MR.summarise(res["held"], res["seqs"])
    L = [f"# Mastery rules on {ds.name} (generated by experiments/mastery_bench)", "",
         f"Signals in this data: {', '.join(ds.signals) or 'right/wrong only'}. "
         f"Streams: {len(res['seqs'])}. Independent checks: {len(ds.checks)}. Advanced checks: "
         f"{len(ds.advanced_checks)}.", ""] + [f"- {x}" for x in ds.notes] + ["",
         "## 1. Held up: the next 3 answers on new questions after the proof", "",
         "| rule | proofs | coverage (streams 4+) | median answers | held up [95% CI] | unproven | lift | likely false "
         "| later day |", "|---|---|---|---|---|---|---|---|---|"]
    for n in res["names"]:
        r = held[n]
        L.append(f"| {descr[n]} | {r['proofs']} | {f(r['coverage_streams_ge4'], '.1%')} | "
                 f"{f(r['answers_to_proof_median'], '.0f')} | {f(r['held_up'], '.3f')} [{f(r['held_up_lo'], '.3f')}, "
                 f"{f(r['held_up_hi'], '.3f')}] | {f(r['unproven_same_point'], '.3f')} | {f(r['lift'], '+.3f')} | "
                 f"{f(r['likely_false'], '.1%')} | {f(r['later_day'], '.3f')} |")
    js = {"held": held}
    if res["check"]:
        ck = score_check(res["check"])
        L += ["", "## 2. The independent check (pass = score >= 0.70)", "",
              "| rule | pairs | proven | pass if proven | pass if not | false proofs [95% CI] | missed masters "
              "| lift within topic [95% CI] |", "|---|---|---|---|---|---|---|---|"]
        for n in res["names"]:
            r = ck[n]
            L.append(f"| {descr[n]} | {r['pairs']} | {f(r['coverage'], '.1%')} | {f(r['pass_if_proven'], '.3f')} | "
                     f"{f(r['pass_if_unproven'], '.3f')} | {f(r['false_proof'], '.1%')} "
                     f"[{f(r['false_proof_ci'][0], '.1%')}, {f(r['false_proof_ci'][1], '.1%')}] | "
                     f"{f(r['missed_masters'], '.1%')} | {f(r['lift'], '+.3f')} "
                     f"[{f(r['lift_ci'][0], '+.3f')}, {f(r['lift_ci'][1], '+.3f')}] |")
        aucs = {n: auc_within_topic(res["conts"], n) for n in ("mean_70", "bkt_095", "s2_075", "b1pl_080",
                                                               "b1pl_080_rw")}
        L += ["", "End-of-practice score vs the check, AUC within topic: "
              + ", ".join(f"{descr[n]} {f(v, '.3f')}" for n, v in aucs.items()), ""]
        js["check"], js["auc"] = ck, aucs
    if res["adv"]:
        ad = score_advanced(res["adv"])
        L += ["", "## 3. Advanced proven vs Proven only (B1PL rules)", "",
              "| rule | proven | reached Advanced | next 3 hard: Advanced | next 3 hard: Proven only "
              "| advanced check pass: Advanced | advanced check pass: Proven only |", "|---|---|---|---|---|---|---|"]
        for n in res["names"]:
            if n not in ad:
                continue
            r = ad[n]
            L.append(f"| {descr[n]} | {r['proven']} | {r['advanced']} ({f(r['advanced_share'], '.0%')}) | "
                     f"{f(r['hard_next_adv'], '.3f')} (n {r['hard_next_n_adv']}) | {f(r['hard_next_pro'], '.3f')} "
                     f"(n {r['hard_next_n_pro']}) | {f(r['adv_check_pass_adv'], '.3f')} (n {r['adv_check_n_adv']}) | "
                     f"{f(r['adv_check_pass_pro'], '.3f')} (n {r['adv_check_n_pro']}) |")
        js["advanced"] = ad
    return "\n".join(L) + "\n", js
