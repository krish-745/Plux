"""Mastery rules inside the core loop's simulator: S2 Signal-Elo (bars 0.75, 0.80) against B1PL (tau 0.80, 0.90).

    PYTHONPATH=. .venv/bin/python -m experiments.mastery_bench.sim_b1pl [--workers 15] [--seeds 3]

The simulator is experiments/core_loop_final/sim.py (unchanged, patched at runtime), run with the 4x-durable learner
model. B1PLScore has MasteryScore's interface and wraps kt_real_data/bayes1pl.Bayes1PL, so core.py persists it through
to_dict / from_dict on every answer. Two runtime hooks (nothing on disk in core_loop_final changes):

- core.apply_answer is wrapped to hand B1PLScore the engine's current calibrated item parameters (Versions) and to
  keep feeding a proven skill's review answers to the posterior, so "Advanced proven" can fire after the proof (the
  core loop only updates the mastery score on practice and confirm answers);
- sim._Sim._answer is wrapped to read the learner's true hard-item probability when a proof or Advanced fires.

Truth. Proven: sim._truth, the learner's true probability of a right unaided answer on a medium (difficulty 5.5)
item, mastered at >= 0.70. Advanced: the mean true probability over the skill's hard items (authored difficulty at or
above the skill's 2/3 quantile), computed with the learner model's own demand and solve-chance functions, mastered
at >= 0.70. The 4x-durable model does depend on item difficulty (demand), so this is a real second truth.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from experiments.core_loop_final import core
from experiments.core_loop_final import items as items_mod
from experiments.core_loop_final import mastery as M
from experiments.core_loop_final import sim as S
from experiments.kt_real_data import bayes1pl as B

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SEEDS = (20261205, 20261206, 20261207)
ICFG = items_mod.ItemConfig()
CUT = 0.70

RULES = {
    "s2_075": ("S2 Signal-Elo, bar 0.75 (core loop today)", {"kind": "s2", "bar": 0.75}),
    "s2_080": ("S2 Signal-Elo, bar 0.80", {"kind": "s2", "bar": 0.80}),
    "b1pl_080": ("B1PL tau 0.80, every signal", {"kind": "b1pl", "tau": 0.80}),
    "b1pl_090": ("B1PL tau 0.90, every signal", {"kind": "b1pl", "tau": 0.90}),
    "b1pl_080_rw": ("B1PL tau 0.80, right/wrong + difficulty only",
                    {"kind": "b1pl", "tau": 0.80, "use_hints": False, "use_attempts": False, "use_time": False,
                     "use_resources": False, "use_changes": False}),
}


# ------------------------------------------------------------------------------------------------ run context
class Ctx:
    """Per-process context the B1PLScore reads (set by the core.apply_answer wrapper and by run_one)."""

    v: core.Versions | None = None
    skill_of: dict[str, str] = {}
    diff_of: dict[str, float] = {}
    items_of: dict[str, list[str]] = {}
    overrides: dict = {}
    episodes: list[dict] = []
    current: dict[tuple[str, str], dict] = {}
    pending: list[tuple] = []
    advanced: bool = False

    @classmethod
    def b_of(cls, item_id: str) -> float:
        v = cls.v
        ip = v.items.get(item_id) if v is not None else None
        return ip.b if ip is not None else items_mod.to_b(cls.diff_of.get(item_id), ICFG)

    @classmethod
    def skill_refs(cls, skill: str) -> tuple[float, float]:
        bs = [cls.b_of(i) for i in cls.items_of.get(skill, [])]
        if not bs:
            return 0.0, 0.0
        return float(np.median(bs)), float(np.quantile(bs, 2 / 3))


class B1PLScore:
    """MasteryScore's interface over Bayes1PL. b, b_ref and b_hard come from the engine's current item parameters."""

    def __init__(self, params: dict | None = None, cut: float = 0.70):
        self.cut = cut
        self.overrides = dict(params if params is not None else Ctx.overrides)
        self.skill: str | None = None
        self._new_model(0.0, None)

    def _new_model(self, b_ref: float, b_hard: float | None) -> None:
        self.m = B.Bayes1PL(b_ref, self.overrides, b_hard=b_hard)

    def _refresh(self) -> None:
        if self.skill is not None:
            self.m.b_ref, self.m.b_hard = Ctx.skill_refs(self.skill)
            if not self.m.p["use_difficulty"]:
                self.m.b_ref = 0.0

    def _answer(self, s: M.Signal) -> B.Answer:
        return B.Answer(
            at=s.at, item_id=s.item_id, b=Ctx.b_of(s.item_id), c=1.0 / s.n_options if s.n_options else 0.0,
            first_correct=bool(s.first_correct), final_correct=bool(s.final_correct), attempts=max(1, s.attempts),
            n_hints=s.hints_before_first, step_hints=sum(1 for k in s.hint_kinds if k == "step"),
            revealed=s.revealed, timed=False,
            seconds=s.active_ms / 1000.0 if s.active_ms else None,
            expected_seconds=s.expected_ms / 1000.0 if s.expected_ms else None, mcq=bool(s.n_options))

    @staticmethod
    def _gradable(s: M.Signal) -> bool:
        return s.final_correct is not None or s.revealed

    def update(self, s: M.Signal) -> None:
        if s.kind == "quiz":
            return
        if self.skill is None:
            self.skill = Ctx.skill_of.get(s.item_id)
        self._refresh()
        if self._gradable(s):
            self.m.update(self._answer(s))

    def score(self) -> float:
        self._refresh()
        return self.m.p_mastered()

    def wants_confirm(self) -> bool:
        self._refresh()
        return self.m.wants_confirm()

    def on_confirm(self, s: M.Signal) -> bool:
        if self.skill is None:
            self.skill = Ctx.skill_of.get(s.item_id)
        self._refresh()
        if not self._gradable(s):
            return False
        return self.m.on_confirm(self._answer(s))

    def advanced_ready(self) -> bool:
        self._refresh()
        return self.m.advanced_ready(need_timed=False)

    def reset(self) -> None:
        self._new_model(*(Ctx.skill_refs(self.skill) if self.skill else (0.0, None)))

    def to_dict(self) -> dict:
        m = self.m
        return {
            "cut": self.cut, "skill": self.skill, "overrides": dict(self.overrides),
            "params": {"bar": m.p["tau"], "tau": m.p["tau"], "target": m.p["target"]},
            "post": [float(x) for x in m.post], "b_ref": float(m.b_ref),
            "b_hard": None if m.b_hard is None else float(m.b_hard),
            "last": m.last.isoformat() if m.last is not None else None, "seen": sorted(m.seen),
            "miss_streak": int(m.miss_streak), "clean": int(m.clean), "clean_items": sorted(m.clean_items),
            "hard_items": sorted(m.hard_items), "timed_hard": sorted(m.timed_hard),
        }

    @classmethod
    def from_dict(cls, d: dict) -> B1PLScore:
        o = cls(params=d["overrides"], cut=d["cut"])
        o.skill = d["skill"]
        m = o.m
        m.post = np.array(d["post"], dtype=float)
        m.b_ref, m.b_hard = d["b_ref"], d["b_hard"]
        m.last = datetime.fromisoformat(d["last"]) if d["last"] is not None else None
        m.seen, m.miss_streak, m.clean = set(d["seen"]), int(d["miss_streak"]), int(d["clean"])
        m.clean_items, m.hard_items, m.timed_hard = set(d["clean_items"]), set(d["hard_items"]), set(d["timed_hard"])
        return o


def _roundtrip_check() -> None:
    Ctx.items_of, Ctx.skill_of, Ctx.diff_of, Ctx.v = {"sk": ["a", "b", "c"]}, {"a": "sk", "b": "sk"}, \
        {"a": 3.0, "b": 6.0, "c": 8.0}, None
    Ctx.overrides = {"tau": 0.8}
    o = B1PLScore()
    t0 = datetime(2026, 1, 1)
    for i, (it, ok) in enumerate([("a", True), ("b", True), ("a", False), ("b", True)]):
        o.update(M.Signal(at=t0.replace(day=1 + i), kind="practice", item_id=it, family=it, fmt="mcq", n_options=4,
                          difficulty=5.0, first_correct=ok, final_correct=ok, attempts=1, hints_before_first=i % 2,
                          hint_kinds=("step",) if i % 2 else (), revealed=False, active_ms=9000, expected_ms=8000.0,
                          first_exposure=True, quiz_score=None))
    d = o.to_dict()
    r = B1PLScore.from_dict(json.loads(json.dumps(d)))
    assert r.to_dict() == d, "B1PLScore does not round-trip"
    assert r.score() == o.score() and r.wants_confirm() == o.wants_confirm()


# ------------------------------------------------------------------------------------------------ patches
def _hard_truth(L, bank, skill: str, hard_ids: dict[str, list[dict]]) -> float:
    lm = S.lm
    st = L.states[skill]
    pre = lm.prereq_readiness(L.states, bank, skill)
    strength = lm._response_strength(st, L.profile, pre, unassisted=True)
    ps = [lm._clamp(lm._solve_chance(strength, lm._question_demand(q, bank), st.misconception,
                                     L.profile.slip_prob), 0.01, 0.99) for q in hard_ids[skill]]
    return float(np.mean(ps))


def install(rule: dict, kg_bank) -> dict[str, list[dict]]:
    """Patch core / mastery / sim for this process. Returns the hard-item lists per skill."""
    from experiments.prototype_2.simulated_learner_suite_4x import learner_model

    S.lm = learner_model
    Ctx.skill_of, Ctx.diff_of, Ctx.items_of = {}, {}, defaultdict(list)
    hard: dict[str, list[dict]] = {}
    by_skill = defaultdict(list)
    for q in kg_bank.questions:
        Ctx.skill_of[q["id"]], Ctx.diff_of[q["id"]] = q["skill_id"], float(q["difficulty"])
        Ctx.items_of[q["skill_id"]].append(q["id"])
        by_skill[q["skill_id"]].append(q)
    for sk, qs in by_skill.items():
        cut = float(np.quantile([float(q["difficulty"]) for q in qs], 2 / 3))
        hard[sk] = [q for q in qs if float(q["difficulty"]) >= cut]
    Ctx.episodes, Ctx.current, Ctx.pending = [], {}, []
    Ctx.advanced = rule["kind"] == "b1pl"

    if rule["kind"] == "s2":
        M._CUT_PARAMS[0.70] = {**M.S2_PARAMS_CUT_070, "bar": rule["bar"]}
    else:
        Ctx.overrides = {k: v for k, v in rule.items() if k != "kind"}
        core.MasteryScore = B1PLScore

    orig_apply = core.apply_answer

    def apply_answer(st, g, item, e, v, icfg, cfg):
        Ctx.v = v
        first_exposure = item.id not in st.seen
        before = st.status
        row = orig_apply(st, g, item, e, v, icfg, cfg)
        key = (st.learner_id, st.skill_id)
        if row["certified"]:
            ep = {"learner": st.learner_id, "skill": st.skill_id, "q": 0, "fired": False, "fired_q": None}
            Ctx.episodes.append(ep)
            Ctx.current[key] = ep
            Ctx.pending.append(("proof", ep))
            if Ctx.advanced and st.score().advanced_ready():
                ep.update(fired=True, fired_q=0)
                Ctx.pending.append(("adv", ep))
        elif (Ctx.advanced and before == "proven" and st.status == "proven"
              and e.mode in (core.REVIEW, core.REVIEW_CONFIRM) and key in Ctx.current):
            ms = st.score()
            ms.update(core.signal_for(e, item, first_exposure))
            st.mastery = ms.to_dict()
            ep = Ctx.current[key]
            ep["q"] += 1
            if not ep["fired"] and ms.advanced_ready():
                ep.update(fired=True, fired_q=ep["q"])
                Ctx.pending.append(("adv", ep))
        return row

    core.apply_answer = apply_answer

    orig_answer = S._Sim._answer

    def _answer(self, L, d, day):
        view = orig_answer(self, L, d, day)
        for what, ep in Ctx.pending:
            ep["hard_truth_" + what] = _hard_truth(L, self.bank, ep["skill"], hard)
            ep["split"] = L.split
            if what == "proof":
                ep["truth_proof"] = self.proofs[-1]["truth"]
        Ctx.pending = []
        return view

    S._Sim._answer = _answer
    return hard


# ------------------------------------------------------------------------------------------------ one run
def run_one(args: tuple[str, int, int, int]) -> dict:
    name, seed, n_learners, days = args
    t0 = time.time()
    from experiments.core_loop.kg import load_kg

    rule = RULES[name][1]
    kg = load_kg(refresh=False, n_learners=n_learners, seed=seed)
    install(rule, kg.bank)
    sim = S._Sim(kg, n_learners, days, seed, CUT)
    sim.run()
    met = S._metrics(sim, CUT)
    eval_learners = [L for L in sim.learners if L.split == "evaluation"]
    ids = [L.learner_id for L in eval_learners]
    per_n = {i: 0 for i in ids}
    per_f = {i: 0 for i in ids}
    for p in sim.proofs:
        if p["learner"] in per_n:
            per_n[p["learner"]] += 1
            per_f[p["learner"]] += int(p["false"])
    runs = [s for L in eval_learners for s in L.skills.values() if s.practised]
    masters = [s for s in runs if s.max_truth >= CUT]
    eval_set = set(ids)
    eps = [e for e in Ctx.episodes if e["learner"] in eval_set and "hard_truth_proof" in e]
    return {
        "rule": name, "seed": seed, "runtime_s": round(time.time() - t0, 1),
        "per_n": [per_n[i] for i in ids], "per_f": [per_f[i] for i in ids],
        "masters": len(masters), "caught": sum(1 for s in masters if any(t >= CUT for t in s.truth_at_proofs)),
        "q2p": [p["q_to_proof"] for p in sim.proofs if p["learner"] in eval_set],
        "proven_counts": [len(L.proven_ever) for L in eval_learners],
        "episodes": [{k: e.get(k) for k in ("fired", "fired_q", "hard_truth_proof", "hard_truth_adv", "truth_proof")}
                     for e in eps],
        "metrics": {k: met[k] for k in ("false_proof", "masters_caught", "questions_to_proof",
                                        "skills_proven_per_learner", "questions_per_learner_mean", "reviews")},
    }


# ------------------------------------------------------------------------------------------------ report
def _ci(per_n, per_f, seed=1, boot=2000):
    per_n, per_f = np.asarray(per_n, float), np.asarray(per_f, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(per_n), size=(boot, len(per_n)))
    den, num = per_n[idx].sum(axis=1), per_f[idx].sum(axis=1)
    v = num[den > 0] / den[den > 0]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if v.size else None


def _proven_stats(rs: list[dict]) -> dict:
    n = [x for r in rs for x in r["per_n"]]
    f = [x for r in rs for x in r["per_f"]]
    q = [x for r in rs for x in r["q2p"]]
    masters, caught = sum(r["masters"] for r in rs), sum(r["caught"] for r in rs)
    return {"proofs": int(sum(n)), "false": int(sum(f)), "false_share": sum(f) / sum(n) if sum(n) else None,
            "false_ci95": _ci(n, f), "masters": masters, "caught": caught,
            "caught_share": caught / masters if masters else None,
            "q_to_proof_median": float(np.median(q)) if q else None,
            "q_to_proof_mean": float(np.mean(q)) if q else None,
            "skills_proven_per_learner": float(np.mean([x for r in rs for x in r["proven_counts"]]))}


def _adv_stats(rs: list[dict]) -> dict:
    eps = [e for r in rs for e in r["episodes"]]
    fired = [e for e in eps if e["fired"]]
    false = [e for e in fired if e["hard_truth_adv"] < CUT]
    hard_ok = [e for e in eps if e["hard_truth_proof"] >= CUT]
    adv_at_proof = [e for e in eps if e["fired"] and e["fired_q"] == 0]
    return {
        "proofs": len(eps), "fired": len(fired), "reached_share": len(fired) / len(eps) if eps else None,
        "false": len(false), "false_share": len(false) / len(fired) if fired else None,
        "q_proof_to_adv_median": float(np.median([e["fired_q"] for e in fired])) if fired else None,
        "fired_at_proof": len(adv_at_proof),
        "proofs_with_hard_truth_ok": len(hard_ok),
        "hard_truth_at_proof_mean": float(np.mean([e["hard_truth_proof"] for e in eps])) if eps else None,
        "hard_truth_at_adv_mean": float(np.mean([e["hard_truth_adv"] for e in fired])) if fired else None,
        "hard_truth_at_proof_of_fired_mean": float(np.mean([e["hard_truth_proof"] for e in fired])) if fired else None,
        "hard_truth_at_proof_share_ok": len(hard_ok) / len(eps) if eps else None,
        "truth_at_proof_mean": float(np.mean([e["truth_proof"] for e in eps])) if eps else None,
    }


def _p(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def _n(x, d=1):
    return "n/a" if x is None else f"{x:.{d}f}"


def _row(label, st):
    ci = st["false_ci95"]
    cit = "" if ci is None else f" [{100 * ci[0]:.1f}, {100 * ci[1]:.1f}]"
    return (f"| {label} | {_p(st['false_share'])}{cit} ({st['false']}/{st['proofs']}) | {_p(st['caught_share'])} "
            f"({st['caught']}/{st['masters']}) | {_n(st['q_to_proof_median'], 0)} | "
            f"{_n(st['skills_proven_per_learner'], 2)} |")


def report(results: list[dict], n_learners: int, days: int, seeds: tuple[int, ...], runtime: float) -> tuple[str, dict]:
    by = defaultdict(list)
    for r in results:
        by[r["rule"]].append(r)
    out: dict = {"config": {"n_learners": n_learners, "days": days, "seeds": list(seeds), "cut": CUT,
                            "learner_model": "prototype_2.simulated_learner_suite_4x.learner_model (durable recall)"},
                 "proven": {}, "proven_by_seed": {}, "advanced": {}, "advanced_by_seed": {}}
    for name, rs in by.items():
        out["proven"][name] = _proven_stats(rs)
        out["proven_by_seed"][name] = {str(r["seed"]): _proven_stats([r]) for r in rs}
        if RULES[name][1]["kind"] == "b1pl":
            out["advanced"][name] = _adv_stats(rs)
            out["advanced_by_seed"][name] = {str(r["seed"]): _adv_stats([r]) for r in rs}
    head = ("| rule | false proofs [95% CI] (n) | masters caught (n) | median questions to proof | skills proven per "
            "learner |\n| --- | --- | --- | --- | --- |")
    L = ["# Mastery rules inside the core loop simulator: S2 vs B1PL", "",
         f"Generated by `experiments/mastery_bench/sim_b1pl.py`. {n_learners} learners per run (two thirds evaluation, "
         f"metrics on those), {days} days, seeds {', '.join(map(str, seeds))}, cut {CUT}. Runtime {runtime:.0f} s "
         "(wall, parallel).", "",
         "## Settings", "",
         "- Simulator: `experiments/core_loop_final/sim.py`, unchanged, run through the real `core.py`; defaults "
         "(300 learners, 30 days, 12 questions a day, cut 0.70).",
         "- Learner model: `prototype_2.simulated_learner_suite_4x.learner_model`, durable-recall bank (the 4x-durable "
         "suite). Set on `sim.lm` at runtime because sim.py's own import path for it is not vendored.",
         "- S2 bars via `mastery._CUT_PARAMS[0.70] = {**S2_PARAMS_CUT_070, 'bar': X}`. B1PL via `core.MasteryScore = "
         "B1PLScore` (`sim_b1pl.py`), Bayes1PL defaults except tau (and the right/wrong switches in the last row).",
         "- B1PL item difficulty b is the engine's current calibrated b (`Versions.items`, nightly calibration), else "
         "the authored difficulty on the ability scale (`items.to_b`), read at every call. b_ref is the median b and "
         "b_hard the 2/3 quantile of the skill's whole bank (practice and holdout), recomputed from the current b "
         "each time. Guessing floor c = 1/n_options for MCQ, else 0 (the core loop's own floor differs slightly).",
         "- Time: the sim's expected times and active times map to seconds, so the slow/rapid parts of B1PL are on. "
         "Resources and answer changes do not exist in the sim.",
         "- Truth. Proven: `sim._truth`, true unaided right probability on a medium (difficulty 5.5) item, mastered "
         "at >= 0.70. Advanced: mean true probability over the skill's hard items (authored difficulty at or above "
         "the skill's 2/3 quantile), same learner-model functions, mastered at >= 0.70. The learner model depends on "
         "item difficulty (demand), so the two truths differ.",
         "- Advanced: `advanced_ready(need_timed=False)`; the sim has no timed mode. The core loop does not update the "
         "mastery score on review answers, so a wrapper feeds a proven skill's review answers to the posterior; the "
         "sim does not pick hard items on purpose, so Advanced fires only when the questions it happens to ask "
         "include 2 different hard ones answered unaided. Q from proof counts those review answers (0 = held at the "
         "proof itself).", ""]
    L += ["## Proven, pooled over seeds", "", head]
    for name in RULES:
        if name in out["proven"]:
            L.append(_row(RULES[name][0], out["proven"][name]))
    L.append("")
    L += ["### Proven, per seed", "", head.replace("| rule", "| rule, seed", 1)]
    for name in RULES:
        for sd, st in out["proven_by_seed"].get(name, {}).items():
            L.append(_row(f"{RULES[name][0]}, {sd}", st))
    L += ["", "## Advanced proven (B1PL rules only; S2 has no Advanced)", "",
          "| rule | proofs | reached Advanced | Advanced false rate (hard truth < 0.70) | median questions proof to "
          "Advanced | fired at the proof | hard truth at proof, mean | hard truth at Advanced, mean | proofs with "
          "hard truth >= 0.70 |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, a in out["advanced"].items():
        L.append(f"| {RULES[name][0]} | {a['proofs']} | {_p(a['reached_share'])} ({a['fired']}) | "
                 f"{_p(a['false_share'])} ({a['false']}/{a['fired']}) | {_n(a['q_proof_to_adv_median'], 0)} | "
                 f"{a['fired_at_proof']} | {_n(a['hard_truth_at_proof_mean'], 3)} | "
                 f"{_n(a['hard_truth_at_adv_mean'], 3)} | {_p(a['hard_truth_at_proof_share_ok'])} |")
    L += ["", "### Advanced, per seed", "", "| rule, seed | proofs | reached | false rate | median q |",
          "| --- | --- | --- | --- | --- |"]
    for name, d in out["advanced_by_seed"].items():
        for sd, a in d.items():
            L.append(f"| {RULES[name][0]}, {sd} | {a['proofs']} | {_p(a['reached_share'])} ({a['fired']}) | "
                     f"{_p(a['false_share'])} ({a['false']}/{a['fired']}) | {_n(a['q_proof_to_adv_median'], 0)} |")
    L += ["", "## Caveats", "",
          "- The simulator is ours, not real students. Its learner model is a mastery-and-demand curve with slips and "
          "misconceptions; a model built like it (a logistic of ability minus item difficulty, which both S2 and B1PL "
          "are) can look better here than on real data. Real-data results are in `DBE.md` and `CODEBENCH.md`.",
          "- False proofs: a proof given while true medium-item probability < 0.70. Masters caught follows sim.py: a "
          "skill run that reached the cut counts as caught when it got a proof at truth >= cut. CIs resample "
          "evaluation learners (2000 draws), seeds pooled for the pooled rows.",
          "- Advanced truth uses the learner model's demand curve; its 0.70 line on hard items is our choice. "
          "Advanced reach depends on which questions the sim happens to ask after the proof, not on a planner that "
          "seeks hard questions, so reach is a floor.", ""]
    return "\n".join(L), out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=15)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--n-learners", type=int, default=300)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--rules", default=",".join(RULES))
    a = ap.parse_args(argv)
    _roundtrip_check()
    seeds = SEEDS[: a.seeds]
    jobs = [(n, s, a.n_learners, a.days) for n in a.rules.split(",") for s in seeds]
    t0 = time.time()
    with Pool(min(a.workers, len(jobs)), maxtasksperchild=1) as pool:
        results = pool.map(run_one, jobs, chunksize=1)
    md, out = report(results, a.n_learners, a.days, seeds, time.time() - t0)
    out["runs"] = [{k: r[k] for k in ("rule", "seed", "runtime_s", "metrics")} for r in results]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "SIM.md").write_text(md)
    (RESULTS / "sim.json").write_text(json.dumps(out, indent=1, default=float))
    print(md)
    print("runtime", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
