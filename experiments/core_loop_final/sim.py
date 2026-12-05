"""Simulate the new core loop (experiments/core_loop_final) over the same simulated cohort as the old loop.

    .venv/bin/python -m experiments.core_loop_final.sim --n-learners 300 --days 30

Same learners as experiments/core_loop (kg.load_kg with the same seed), same day protocol as core_loop/loop.py:
each day, for each learner in case order, (a) due reviews first (one question per due proven skill, plus one
fresh holdout check when a review fails), then (b) practice on the next skill (course topological order,
prerequisites proven or >= 0.60) until the 12-question budget is spent. Confirms always run and count toward the
budget. Study questions mutate the learner's live states; assessment questions (confirm, review_confirm) run on a
deep copy. Each question advances the clock 3 minutes. After all learners, the nightly jobs run and a new CoreLoop
is built on the same store.

Metrics use evaluation learners only (two thirds of the cohort). Writes results/SIM.json and results/SIM.md.
Nothing is read from the network; the KG comes from the local bank folder (refresh=False).
"""

from __future__ import annotations

import argparse
import copy
import json
import statistics
import sys
import time
from datetime import timedelta
from pathlib import Path

import numpy as np

from experiments.core_loop.kg import load_kg
from experiments.core_loop.loop import BUDGET_MS, PREREQ_BAR, STEP, _course_order
from experiments.core_loop_final import nightly
from experiments.core_loop_final.core import CONFIRM, PRACTICE, REVIEW, REVIEW_CONFIRM, AnswerEvent, Decision, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.items import ItemConfig
from experiments.core_loop_final.store import MemoryStore
try:
    from experiments.core_loop_final.planner.simulated_learner_suite_4x import learner_model as lm
except ImportError:  # the benchmark simulator is not vendored; _truth needs it
    lm = None

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
OLD_MAIN = HERE.parent / "core_loop" / "results" / "main.json"
BOOT = 2000
PER_DAY = 12
NOTES = [
    "Learners and cohort: experiments.core_loop.kg.load_kg(refresh=False, seed) as the old loop; metrics on "
    "evaluation learners only.",
    "expected_ms per format|band is the median of development learners' first-attempt active times from practice "
    "answers (as the old loop); Items are re-registered each morning with the table so far.",
    "Practice and review questions come from practice items (fresh first), as the old loop; holdout items are kept "
    "for certification and review checks (fresh first, then the least-shown).",
    "Reviews (config review_check=daily, card_starts=proof): a review is due once its FSRS due time is before the "
    "start of the learner's day, and the card starts with a Good at the proof. With review_check=live and "
    "card_starts=first_answer (the first version) reviews per proven skill were 13.67 and lapses 285.",
    "Prerequisites passed to next_skill are restricted to the learner's course skills, as the old loop's scope rule. "
    "Without this, an out-of-scope prerequisite would never be proven and block its dependents.",
    "A skill that returns no question is skipped for the rest of the day (old loop: _focus moves on). Practice stops "
    "when next_skill returns nothing.",
    "next_skill puts due reviews first; with the daily check nothing new falls due during the day.",
    "Masters caught follows the old compute_metrics: a skill run counts as caught when a certification happened at "
    "truth >= cut. The looser count (any certification) is reported as well.",
    "Truth at certification is the reference mastery probability at the confirm (assessment does not change states, "
    "so it equals the truth after the practice answer).",
    "Calibration is the new nightly calibrate_items (watermarked Newton update, min 10 answers), not the old "
    "ItemBank. IRT takes over only when the nightly gate allows it (500 paired calibrated answers, log loss at least "
    "as good as LKT).",
]


def _ci(per_n: np.ndarray, per_f: np.ndarray, boot: int, seed: int):
    if boot <= 0 or per_n.sum() <= 0:
        return None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(per_n), size=(boot, len(per_n)))
    den = per_n[idx].sum(axis=1)
    num = per_f[idx].sum(axis=1)
    vals = np.where(den > 0, num / np.maximum(den, 1), np.nan)
    vals = vals[np.isfinite(vals)]
    if vals.size == 0:
        return None
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return [float(lo), float(hi)]


def _share(num: int, den: int):
    return float(num / den) if den else None


class _Skill:
    """Per (learner, skill) bookkeeping that the old loop kept in _Run."""

    def __init__(self):
        self.practised = False
        self.status = "new"
        self.max_truth = 0.0
        self.truth_at_proofs: list[float] = []
        self.episode_q = 0
        self.proofs = 0
        self.lapses = 0


class _Learner:
    def __init__(self, case, env, order: list[str], prereqs: dict[str, list[str]]):
        case_id, learner_id, split, courses, starts_at, profile = case
        self.case_id, self.learner_id, self.split = case_id, learner_id, split
        self.courses = list(courses)
        self.start = starts_at
        self.profile = profile
        self.order = order
        self.prereqs = prereqs
        self.states = env.reconstruct_states_at(case_id, starts_at, [], [], {})
        self.clock = starts_at
        self.budget = 0
        self.n_pres = 0
        self.skills: dict[str, _Skill] = {}
        self.proven_ever: list[str] = []


class _Sim:
    def __init__(self, kg, n_learners: int, days: int, seed: int, cut: float):
        self.env, self.bank, cases = kg.env, kg.bank, kg.cases
        self.days, self.seed, self.cut = days, seed, cut
        self.store = MemoryStore()
        self.loop = CoreLoop(self.store)
        order = _course_order(self.bank, cases)
        self.learners = []
        for c in cases:
            o = order[c[1]]
            scope = set(o)
            prereqs = {sk: [p for p in self.bank.skill_by_id[sk]["prerequisites"] if p in scope] for sk in o}
            self.learners.append(_Learner(c, self.env, o, prereqs))
        self.by_id = {L.learner_id: L for L in self.learners}
        self.exp_samples: dict[str, list[float]] = {}
        self.expected: dict[str, float] = {}
        self.n_events = 0
        self.presentations: list[dict] = []
        self.proofs: list[dict] = []
        self.lapses: list[dict] = []
        self.certifications: list[dict] = []
        self.nightly_days: list[dict] = []
        self.blocked_days = 0
        self.over_budget_confirms = 0
        self.practice_exhausted = 0

    # ----- helpers ---------------------------------------------------------------------------------
    def _truth(self, L: _Learner, skill: str) -> float:
        if lm is None:
            raise RuntimeError("sim needs the benchmark learner model (not vendored here)")
        return float(lm.reference_mastery_prob(L.states, L.profile, self.bank, skill))

    def _register(self):
        items = []
        for q in self.bank.questions:
            items.append(Item(
                id=q["id"], skill_id=q["skill_id"], family=q["family"], format=q["format"],
                n_options=len(q["options"]) if q.get("options") else None, difficulty=q["difficulty"],
                split=q["split"], expected_ms=self.expected.get(f"{q['format']}|{q['band']}")))
        self.loop.register_items(items)

    def _event(self, L: _Learner, q: dict, mode: str, events: list[dict], at) -> AnswerEvent:
        evs = sorted(events, key=lambda e: e["event_index"])
        subs = [e for e in evs if e["kind"] == "submission"]
        first = subs[0] if subs else None
        hint_kinds = tuple(e["hint_kind"] for e in evs
                           if e["kind"] == "hint" and first is not None and e["event_index"] < first["event_index"])
        self.n_events += 1
        return AnswerEvent(
            event_id=f"ev_{L.learner_id}_{self.n_events}", learner_id=L.learner_id, skill_id=q["skill_id"],
            item_id=q["id"], at=at, mode=mode,
            first_correct=bool(first["is_correct"]) if first else None,
            final_correct=bool(subs[-1]["is_correct"]) if subs else None,
            attempts=len(subs), hints_before_first=len(hint_kinds), hint_kinds=hint_kinds,
            revealed=any(e["kind"] == "solution_reveal" for e in evs),
            active_ms=first.get("active_ms") if first else None)

    # ----- one question ----------------------------------------------------------------------------
    def _answer(self, L: _Learner, d: Decision, day: int) -> dict:
        """Present the question the engine asked for, record the answer, update the old-loop bookkeeping."""
        q = self.bank.question_by_id[d.item_id]
        skill = q["skill_id"]
        rec = L.skills.setdefault(skill, _Skill())
        assessment = d.mode in (CONFIRM, REVIEW_CONFIRM)
        if d.mode == PRACTICE:
            rec.practised = True
        truth_before = self._truth(L, skill)
        at = L.clock
        kind = "assessment" if assessment else "study"
        sid = f"ses_{L.learner_id}_c{L.n_pres}" if assessment else f"ses_{L.learner_id}_d{day}"
        states = copy.deepcopy(L.states) if assessment else L.states
        g = self.env.present_question(
            case_id=L.case_id, session_id=sid, session_kind=kind,
            opportunity_id=f"opp_{L.learner_id}_{L.n_pres}", question_id=q["id"], presented_at=at,
            remaining_budget_ms=BUDGET_MS, earlier_opportunities=[], earlier_events=[],
            session_kind_by_id={sid: kind}, precomputed_states=states)
        L.clock = at + STEP
        L.n_pres += 1
        truth_after = self._truth(L, skill)
        L.budget -= 1
        if assessment and L.budget < 0:
            self.over_budget_confirms += 1
        if rec.practised:
            rec.max_truth = max(rec.max_truth, truth_after)

        view = self.loop.record_answer(self._event(L, q, d.mode, g.events, at))
        log_row = self.store.log[-1]  # record_answer appended this answer's log row
        first_correct = log_row["first_correct"]
        if d.mode in (PRACTICE, CONFIRM):
            rec.episode_q += 1
        prev = rec.status
        rec.status = view["status"]
        if prev == "proven" and rec.status == "practising":
            rec.lapses += 1
            rec.episode_q = 0
            self.lapses.append({"learner": L.learner_id, "split": L.split, "skill": skill, "day": day,
                                "truth": truth_before, "mode": d.mode})
        if view.get("certified"):
            truth = truth_after
            rec.proofs += 1
            rec.truth_at_proofs.append(truth)
            if skill not in L.proven_ever:
                L.proven_ever.append(skill)
            self.proofs.append({"learner": L.learner_id, "split": L.split, "skill": skill, "day": day,
                                "q_to_proof": rec.episode_q, "truth": truth, "false": truth < self.cut})
            prior = [r["mode"] for r in self.store.log[:-1]
                     if r["learner_id"] == L.learner_id and r["skill_id"] == skill]
            self.certifications.append({"learner": L.learner_id, "skill": skill, "day": day, "mode": d.mode,
                                        "prior_modes": prior})
        if d.mode == PRACTICE and first_correct is not None and L.split == "development":
            if log_row["active_ms"] is not None:
                self.exp_samples.setdefault(f"{q['format']}|{q['band']}", []).append(float(log_row["active_ms"]))
        self.presentations.append({
            "learner": L.learner_id, "split": L.split, "skill": skill, "day": day, "mode": d.mode,
            "item": q["id"], "first_correct": first_correct, "final_correct": log_row["final_correct"],
            "p_pred": d.p, "model": d.model, "truth_before": truth_before, "truth_after": truth_after})
        return view

    # ----- day phases ------------------------------------------------------------------------------
    def _review_phase(self, L: _Learner, day: int) -> None:
        for due in self.loop.due_reviews(L.learner_id, L.clock):
            if L.budget <= 0:
                continue
            skill = due["skill_id"]
            d = self.loop.next_question(L.learner_id, skill, L.clock)
            if d.item_id is None:
                continue
            view = self._answer(L, d, day)
            if view["pending"] == REVIEW_CONFIRM:  # a failed review: one fresh check decides
                d2 = self.loop.next_question(L.learner_id, skill, L.clock)
                if d2.item_id is not None:
                    self._answer(L, d2, day)

    def _practice_phase(self, L: _Learner, day: int) -> None:
        blocked: set[str] = set()
        while L.budget > 0:
            ordered = [s for s in L.order if s not in blocked]
            skill = self.loop.next_skill(L.learner_id, ordered, L.prereqs, L.clock, prereq_bar=PREREQ_BAR)
            if skill is None or skill in blocked:
                break
            d = self.loop.next_question(L.learner_id, skill, L.clock)
            if d.item_id is None:
                blocked.add(skill)
                self.practice_exhausted += 1
                continue
            view = self._answer(L, d, day)
            if view["pending"] == CONFIRM:  # mastery score ready: one fresh unaided question certifies
                d2 = self.loop.next_question(L.learner_id, skill, L.clock)
                if d2.item_id is not None:
                    self._answer(L, d2, day)
        if blocked:
            self.blocked_days += 1

    # ----- whole run -------------------------------------------------------------------------------
    def run(self) -> None:
        for day in range(1, self.days + 1):
            self._register()
            for L in self.learners:
                L.clock = L.start + timedelta(days=day - 1)
                L.budget = PER_DAY
                self._review_phase(L, day)
                self._practice_phase(L, day)
            for key, vals in self.exp_samples.items():
                if vals:
                    self.expected[key] = float(statistics.median(vals))
            end = self.learners[0].start + timedelta(days=day)
            out = nightly.run_all(self.store, end)
            self.loop = CoreLoop(self.store)
            cal = out["calibrate_items"]
            self.nightly_days.append({
                "day": day,
                "calibrate": cal.get("action"), "calibrate_updated": cal.get("updated", 0),
                "gate": out["gate"].get("action"), "irt_allowed": out["gate"].get("irt_allowed"),
                "calibrated_total": sum(1 for v in self.store.item_param_rows().values() if v[3]),
            })


def _metrics(sim: _Sim, cut: float) -> dict:
    eval_ids = {L.learner_id for L in sim.learners if L.split == "evaluation"}
    eval_learners = [L for L in sim.learners if L.split == "evaluation"]
    pres = [p for p in sim.presentations if p["learner"] in eval_ids]
    proofs = [p for p in sim.proofs if p["learner"] in eval_ids]
    lapses = [x for x in sim.lapses if x["learner"] in eval_ids]

    # False proofs, learner-clustered bootstrap CI (as run.py).
    per_n = {i: 0 for i in eval_ids}
    per_f = {i: 0 for i in eval_ids}
    for p in proofs:
        per_n[p["learner"]] += 1
        per_f[p["learner"]] += int(p["false"])
    ids = [L.learner_id for L in eval_learners]
    ci = _ci(np.array([per_n[i] for i in ids], float), np.array([per_f[i] for i in ids], float), BOOT, sim.seed)

    # Masters caught: skill runs (practised) that reached the cut; caught = a proof at truth >= cut (old rule).
    runs = [(L, s) for L in eval_learners for s in L.skills.values() if s.practised]
    masters = [s for _, s in runs if s.max_truth >= cut]
    caught = [s for s in masters if any(t >= cut for t in s.truth_at_proofs)]
    caught_loose = [s for s in masters if s.proofs > 0]

    q2p = np.array([p["q_to_proof"] for p in proofs], float)
    proven_counts = [len(L.proven_ever) for L in eval_learners]
    proven_end = [sum(1 for s in L.skills.values() if s.status == "proven") for L in eval_learners]

    # Picker: practice answers on evaluation learners, from the log (stage = who picked).
    practice_rows = [r for r in sim.store.log if r["mode"] == PRACTICE and r["learner_id"] in eval_ids]
    by_stage = {}
    for stage in ("lkt", "irt"):
        rows = [r for r in practice_rows if r["stage"] == stage and r["first_correct"] is not None]
        if not rows:
            by_stage[stage] = {"n": 0}
            continue
        p = np.array([r["p_irt"] if stage == "irt" else r["p_lkt"] for r in rows], float)
        y = np.array([float(r["first_correct"]) for r in rows], float)
        by_stage[stage] = {"n": len(rows), "observed_success": float(y.mean()), "mean_predicted_p": float(p.mean()),
                           "brier": float(np.mean((p - y) ** 2))}

    n_cert_confirm = sum(1 for p in pres if p["mode"] == CONFIRM)
    n_review = sum(1 for p in pres if p["mode"] == REVIEW)
    n_review_confirm = sum(1 for p in pres if p["mode"] == REVIEW_CONFIRM)
    lapses_at_cut = sum(1 for x in lapses if x["truth"] >= cut)
    final_version = sim.store.load_versions(ItemConfig())
    final_stage_irt = sum(1 for L in eval_learners for sk in L.skills
                          if (st_ := sim.store.load_skill(L.learner_id, sk)) is not None and st_.stage == "irt")
    cal_final = sum(1 for v in sim.store.item_param_rows().values() if v[3])
    return {
        "cut": cut,
        "learners_evaluation": len(eval_learners),
        "presentations_evaluation": len(pres),
        "false_proof": {"share": _share(sum(p["false"] for p in proofs), len(proofs)), "ci95": ci,
                        "proofs": len(proofs), "false": sum(p["false"] for p in proofs)},
        "masters_caught": {"share": _share(len(caught), len(masters)), "caught": len(caught),
                           "runs_reaching_cut": len(masters), "skill_runs": len(runs)},
        "masters_caught_any_certification": {"share": _share(len(caught_loose), len(masters)),
                                             "caught": len(caught_loose)},
        "questions_to_proof": {"mean": float(q2p.mean()) if q2p.size else None,
                               "median": float(np.median(q2p)) if q2p.size else None},
        "questions_per_learner_mean": float(np.mean([sum(1 for p in pres if p["learner"] == i)
                                                     for i in ids])) if ids else None,
        "skills_proven_per_learner": {"mean": float(np.mean(proven_counts)) if proven_counts else None,
                                      "median": float(np.median(proven_counts)) if proven_counts else None,
                                      "at_end_mean": float(np.mean(proven_end)) if proven_end else None},
        "practice": {"n": len(practice_rows),
                     "irt_share": _share(sum(1 for r in practice_rows if r["stage"] == "irt"), len(practice_rows)),
                     "by_stage": by_stage},
        "confirms": {"certification_confirms": n_cert_confirm, "review_confirms": n_review_confirm,
                     "per_proof": _share(n_cert_confirm, len(proofs))},
        "reviews": {"review_questions": n_review, "per_proof": _share(n_review, len(proofs)),
                    "lapses": len(lapses), "lapses_truth_at_or_above_cut": lapses_at_cut},
        "gate": {"irt_allowed": final_version.irt_allowed, "version": final_version.gate_version,
                 "nights_irt_allowed": sum(1 for d in sim.nightly_days if d["irt_allowed"]),
                 "skill_runs_on_irt_at_end": final_stage_irt},
        "calibration": {"items_calibrated_final": cal_final,
                        "calibrated_by_day": [d["calibrated_total"] for d in sim.nightly_days],
                        "nights_with_updates": sum(1 for d in sim.nightly_days if d["calibrate_updated"])},
        "counters": {"over_budget_confirms": sim.over_budget_confirms, "blocked_learner_days": sim.blocked_days,
                     "practice_skill_exhausted": sim.practice_exhausted},
        "expected_ms": dict(sorted(sim.expected.items())),
    }


def run(n_learners: int = 300, days: int = 30, seed: int = 20261205, cut: float = 0.70) -> dict:
    """Run the new core loop over the cohort. Deterministic for a seed. Returns the metrics and an audit list."""
    from experiments.core_loop.kg import load_kg as _load

    kg = _load(refresh=False, n_learners=n_learners, seed=seed)
    sim = _Sim(kg, n_learners, days, seed, cut)
    sim.run()
    out = _metrics(sim, cut)
    out.update({"config": {"n_learners": n_learners, "days": days, "seed": seed, "cut": cut,
                           "kg_source": kg.source},
                "certifications": sim.certifications,
                "counts": {"presentations": len(sim.presentations), "proofs": len(sim.proofs),
                           "store_log_rows": len(sim.store.log)}})
    return out


def _old_main() -> dict | None:
    if not OLD_MAIN.exists():
        return None
    d = json.loads(OLD_MAIN.read_text(encoding="utf-8"))
    m = d["metrics"]
    return {
        "source": str(OLD_MAIN.relative_to(HERE.parents[1])), "cut": m["cut"],
        "false_proof_share": m["false_proof"]["share"], "false_proof_ci95": m["false_proof"]["ci95"],
        "masters_caught_share": m["masters_caught"]["share"],
        "questions_to_proof_mean": m["questions_to_proof"]["mean"],
        "questions_to_proof_median": m["questions_to_proof"]["median"],
        "skills_proven_per_learner_mean": m["skills_proven_per_learner"]["mean"],
        "irt_answer_share": m["picker"]["irt_answer_share"],
        "questions_per_learner_mean": m["per_learner"]["questions_mean"],
        "confirms_per_proof": m["confirm_questions_per_proof"],
        "reviews_per_proof": m["reviews"]["per_proven_skill"],
        "lapses": m["reviews"]["lapsed"],
        "calibrated_items": m["calibrated_by_day30"],
    }


def _pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def _num(x, d=1) -> str:
    return "n/a" if x is None else f"{x:.{d}f}"


def write_md(new: dict, old: dict | None, runtime_s: float) -> str:
    ci = new["false_proof"]["ci95"]
    ci_txt = "" if ci is None else f" [{100 * ci[0]:.1f}, {100 * ci[1]:.1f}]"
    oci = old["false_proof_ci95"] if old else None
    oci_txt = "" if not oci else f" [{100 * oci[0]:.1f}, {100 * oci[1]:.1f}]"
    st = new["practice"]["by_stage"]
    rows = [
        ("False proofs [95% CI]", _pct(old["false_proof_share"]) + oci_txt if old else "n/a",
         _pct(new["false_proof"]["share"]) + ci_txt),
        ("Masters caught", _pct(old["masters_caught_share"]) if old else "n/a",
         f"{_pct(new['masters_caught']['share'])} ({new['masters_caught']['caught']}/{new['masters_caught']['runs_reaching_cut']})"),
        ("Masters caught, any certification (loose)", "n/a", _pct(new["masters_caught_any_certification"]["share"])),
        ("Questions to proof, mean / median",
         f"{_num(old['questions_to_proof_mean'])} / {_num(old['questions_to_proof_median'])}" if old else "n/a",
         f"{_num(new['questions_to_proof']['mean'])} / {_num(new['questions_to_proof']['median'])}"),
        ("Skills proven per learner, mean",
         _num(old["skills_proven_per_learner_mean"], 2) if old else "n/a",
         _num(new["skills_proven_per_learner"]["mean"], 2)),
        ("Questions per learner (30 days, mean)", _num(old["questions_per_learner_mean"]) if old else "n/a",
         _num(new["questions_per_learner_mean"])),
        ("IRT share of practice questions", _pct(old["irt_answer_share"]) if old else "n/a",
         _pct(new["practice"]["irt_share"])),
        ("Practice success, LKT (first try)", "n/a",
         f"{_pct(st['lkt'].get('observed_success'))} (n {st['lkt']['n']}, brier {_num(st['lkt'].get('brier'), 3)})"),
        ("Practice success, IRT (first try)", "n/a",
         f"{_pct(st['irt'].get('observed_success'))} (n {st['irt']['n']})" if st["irt"]["n"] else "no IRT answers"),
        ("Confirms per proof", _num(old["confirms_per_proof"], 2) if old else "n/a",
         _num(new["confirms"]["per_proof"], 2)),
        ("Reviews per proven skill", _num(old["reviews_per_proof"], 2) if old else "n/a",
         _num(new["reviews"]["per_proof"], 2)),
        ("Lapses (evaluation learners)", str(old["lapses"]) if old else "n/a", str(new["reviews"]["lapses"])),
        ("Items calibrated at end", str(old["calibrated_items"]) if old else "n/a",
         str(new["calibration"]["items_calibrated_final"])),
        ("IRT gate open at end", "n/a", f"{new['gate']['irt_allowed']} (nights open {new['gate']['nights_irt_allowed']})"),
    ]
    lines = [
        "# Core loop (final) simulator vs old loop",
        "",
        f"Generated by `experiments/core_loop_final/sim.py`: {new['config']['n_learners']} learners "
        f"({new['learners_evaluation']} evaluation), {new['config']['days']} days, seed {new['config']['seed']}, "
        f"cut {new['config']['cut']:.2f}, KG source: {new['config']['kg_source']}. Runtime {runtime_s:.0f} s.",
        "",
        f"Old loop numbers: `{old['source'] if old else 'not found'}` (main run).",
        "",
        "| Metric | Old loop (main) | New core loop |",
        "| --- | --- | --- |",
    ]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    lines += ["", "## Notes on the port", ""] + [f"- {n}" for n in NOTES] + [""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n-learners", type=int, default=300)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--seed", type=int, default=20261205)
    ap.add_argument("--cut", type=float, default=0.70)
    args = ap.parse_args(argv)
    t0 = time.time()
    res = run(n_learners=args.n_learners, days=args.days, seed=args.seed, cut=args.cut)
    runtime = time.time() - t0
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "SIM.json").write_text(json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (RESULTS / "SIM.md").write_text(write_md(res, _old_main(), runtime), encoding="utf-8")
    fp = res["false_proof"]
    print(f"false proofs {_pct(fp['share'])} ({fp['false']} of {fp['proofs']}), masters caught "
          f"{_pct(res['masters_caught']['share'])}, questions to proof {_num(res['questions_to_proof']['mean'])} mean / "
          f"{_num(res['questions_to_proof']['median'])} median, skills proven per learner "
          f"{_num(res['skills_proven_per_learner']['mean'], 2)}, IRT share {_pct(res['practice']['irt_share'])}")
    print(f"runtime {runtime:.1f} s; wrote {RESULTS / 'SIM.json'} and {RESULTS / 'SIM.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
