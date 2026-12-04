"""Replay short diagnostic policies in the full Unified Loop with the same proof and review rules."""

import argparse
import json
import multiprocessing
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from experiments.prototype_2.config import Config
from experiments.prototype_2.simulated_learner_suite_4x import benchmark_4x as lab
from experiments.unified_loop import diagnostic_models as models, simulate, simulate_cold_start
from experiments.unified_loop.pipeline import Offer
from experiments.unified_loop.simulate_diagnostic import HANDOFF, make_model, rank

ARMS = ("unified", "grid_opening", "wide_irt_opening", "lkt_opening", "guess_elo_opening", "bkt_opening")
HEAD_TO_HEAD = ("irt_fsrs", "integration_ladder", "unified", "lkt_opening")
STARTERS = {
    "grid_opening": "grid",
    "wide_irt_opening": "laplace_wide",
    "lkt_opening": "lkt",
    "guess_elo_opening": "guess_elo",
    "bkt_opening": "bkt",
}
_STATE = None


class DiagnosticLoop(simulate.SimulatedLoop):
    """Use an opening picker within the first study day of a skill, up to four accepted checks."""

    def __init__(self, *args, opening, fitted, **kwargs):
        super().__init__(*args, **kwargs)
        self.opening = opening
        self.fitted = fitted
        self.starters = {}
        self.start_dates = {}
        self.accepted = defaultdict(int)
        self.finished = set()
        self.starter_picks = 0

    def _starter(self, skill, at):
        model = self.starters.get(skill)
        if model is None:
            current = self._ability_state(skill, at)
            model = make_model(self.opening, current.theta, current.var, self.cfg, self.fitted)
        return model

    def _active(self, skill, at, intent):
        return (intent in {"diagnose", "practice"} and skill not in self.finished
                and self.accepted[skill] < HANDOFF and self.start_dates.get(skill, at.date()) == at.date())

    def _pick(self, skill, at, seconds, excluded, intent):
        ordinary = super()._pick(skill, at, seconds, excluded, intent)
        if ordinary is None or not self._active(skill, at, intent):
            return ordinary
        candidates = [q for q in self._bank[skill] if q not in excluded and q not in self.notebook
                      and q not in self.seen and self.expected[q] <= seconds]
        if not candidates:
            return ordinary
        params = {q: self._item_parameters(q) for q in candidates}
        model = self._starter(skill, at)
        q = rank(model, candidates, params)
        return Offer(skill, q, intent, at, self.expected[q], model.predict(params[q]))

    def record(self, opportunity_id, offer, closed_at, answers=(), **kwargs):
        if opportunity_id in self.ledger:
            return super().record(opportunity_id, offer, closed_at, answers, **kwargs)
        skill = offer.skill_id
        active = self._active(skill, offer.at, offer.intent)
        starter = self._starter(skill, offer.at) if active else None
        row = super().record(opportunity_id, offer, closed_at, answers, **kwargs)
        if not active:
            # A worked example or a review can update the main belief during the opening day.
            self.finished.add(skill)
            self.starters.pop(skill, None)
            return row
        self.start_dates.setdefault(skill, offer.at.date())
        self.starter_picks += 1
        if len(row.answers) == 1 and row.proof_updated and row.close_reason == "submitted" and row.weights[0] > 0:
            self.starters[skill] = starter
            starter.observe(self._item_parameters(offer.question_id), row.answers[0].correct, row.weights[0])
            self.accepted[skill] += 1
            if self.opening == "grid":
                theta, variance = starter.moments()
                self.states[skill] = replace(self.states[skill], theta=theta, var=variance)
        elif any(row.weights):
            self.finished.add(skill)
        if skill in self.finished or self.accepted[skill] >= HANDOFF:
            self.starters.pop(skill, None)
        return row


def run_case(task):
    policy, case_id = task
    if policy in {"irt_fsrs", "integration_ladder"}:
        return simulate._run(task)
    release, code, cfg, weights, trusted, fitted = _STATE
    code.settings.use("d017")
    case = release.cases[case_id]
    args = (release.graph, release.expected, trusted, code, case_id, lab.parse_utc(case["starts_at"]))
    if policy == "unified":
        arm = simulate.SimulatedLoop(*args, config=cfg, weights=weights)
    else:
        arm = DiagnosticLoop(*args, config=cfg, weights=weights, opening=STARTERS[policy], fitted=fitted)
    episode = simulate_cold_start.ColdStartEpisode(release, case_id, arm, code.settings.REVIEW_CAP_PER_WEEK)
    row = episode.run()
    row.update(
        early=dict(episode.early), field_observations=0,
        opening_questions=getattr(arm, "starter_picks", 0),
        opening_completions=sum(n == HANDOFF for n in getattr(arm, "accepted", {}).values()),
    )
    return row


def main():
    global _STATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--head-to-head", action="store_true",
                        help="Compare Prototype 2, Integration, Unified, and LKT-to-IRT")
    parser.add_argument("--diagnostic-results", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1 or (args.limit is not None and args.limit < 1):
        parser.error("worker and case counts must be positive")
    release = lab.Release4x(simulate.DURABLE_RECALL_RELEASE, timeline_dir=lab.RELEASE_DIR)
    release.practice_by_band = defaultdict(list)
    trusted = set()
    for q in release.bank.questions:
        if q["split"] == "practice":
            release.practice_by_band[q["skill_id"], q["band"]].append(q)
            if q["answer"] is not None:
                trusted.add(q["id"])
    config_path = lab.RELEASE_DIR / "tuned_irt_config.json"
    tuned = json.loads(config_path.read_text())
    diagnostic = json.loads(args.diagnostic_results.read_text())
    release_sha = lab.digest(simulate.DURABLE_RECALL_RELEASE / "manifest.json")
    config_sha = lab.digest(config_path)
    if diagnostic["manifest_sha256"] != release_sha or diagnostic["irt_config_sha256"] != config_sha:
        raise ValueError("Diagnostic coefficients were fitted against another release or IRT preset")
    cfg = Config.from_json(tuned["config"])
    code = simulate.load_integration()
    _STATE = release, code, cfg, tuple(tuned["fsrs_weights"]), trusted, (
        diagnostic["count_coefficients"]["fixed"]
    )
    simulate._STATE = release, code, tuned, trusted
    cases = [case["case_id"] for case in release.cases.values()
             if release.learners[case["learner_id"]] == "evaluation"][:args.limit]
    fork = multiprocessing.get_context("fork")
    results = {}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=fork) as pool:
        for name in HEAD_TO_HEAD if args.head_to_head else ARMS:
            results[name] = list(pool.map(run_case, ((name, case) for case in cases), chunksize=2))
            print(f"Finished {name}: {len(cases)} cases", flush=True)
    document = {
        "manifest_sha256": release_sha, "irt_config_sha256": config_sha,
        "diagnostic_results_sha256": lab.digest(args.diagnostic_results), "integration_ref": simulate.INTEGRATION_REF,
        "opening": {"max_independent_answers": HANDOFF, "max_span": "first UTC study day per skill"},
        "arms": {
            name: ({**simulate_cold_start.summarize(rows),
                    "opening_questions": sum(r["opening_questions"] for r in rows),
                    "completed_openings": sum(r["opening_completions"] for r in rows)}
                   if "early" in rows[0] else simulate.summarize(rows))
            for name, rows in results.items()
        },
        "paired_vs_unified": {
            name: {k: lab.paired_delta(rows, results["unified"], k) for k in lab.CHECKPOINTS}
            for name, rows in results.items() if name != "unified"
        },
    }
    if args.head_to_head:
        document["timeline_manifest_sha256"] = lab.digest(lab.RELEASE_DIR / "manifest.json")
        document["paired_lkt_minus"] = {
            name: {k: lab.paired_delta(results["lkt_opening"], rows, k) for k in lab.CHECKPOINTS}
            for name, rows in results.items() if name != "lkt_opening"
        }
    args.out.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
