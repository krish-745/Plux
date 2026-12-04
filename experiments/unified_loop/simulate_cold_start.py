"""Compare question calibration policies on the frozen durable-recall suite."""

import argparse
import json
import multiprocessing
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from dataclasses import replace
from datetime import timedelta
from math import log
from pathlib import Path
from statistics import fmean

from experiments.prototype_2 import item_params
from experiments.prototype_2.config import Config
from experiments.prototype_2.simulated_learner_suite_4x import benchmark_4x as lab
from experiments.prototype_2.simulated_learner_suite_4x.learner_model import init_skill_states
from experiments.unified_loop import calibration, simulate
from experiments.unified_loop.pipeline import FORMATS, Offer

ARMS = ("unified", "authored_restricted", "balanced_pilot", "provisional_practice", "fixed_diagnostic")
FIELD_ARMS = {"provisional_practice", "fixed_diagnostic"}
_STATE = None


class CalibratedLoop(simulate.SimulatedLoop):
    def __init__(self, *args, policy, pilot, field, reserved, **kwargs):
        promoted = field if policy in FIELD_ARMS else {}
        self.estimates = {q: item for q, item in pilot.items() if item.ready()} | promoted
        self.policy = policy
        self.practice_exclusions = reserved - promoted.keys()
        if policy != "authored_restricted":
            # Neutral fallbacks are independent of the bank's authored ranks.
            kwargs["calibrated_b"] = dict.fromkeys(args[0].items, 0.0)
            kwargs["calibrated_b"].update({q: item.difficulty for q, item in self.estimates.items()})
        super().__init__(*args, **kwargs)
        self.panel = {
            skill: tuple(sorted((q for q in items if q in pilot and pilot[q].ready()),
                                key=lambda q: (abs(pilot[q].difficulty), q))[:2])
            for skill, items in self._bank.items()
        }
        self.field_observations = 0
        self.field_shows = set()

    def _probability(self, view, params):
        if self.policy != "authored_restricted" and params.question_id in self.graph.items:
            estimate = self.estimates.get(params.question_id)
            variance = estimate.variance if estimate else calibration.NEUTRAL_VARIANCE
            view = replace(view, var=view.var + variance)
        return super()._probability(view, params)

    def _pick(self, skill, at, seconds, excluded, intent):
        excluded = set(excluded)
        count = self.presentations[skill]
        ordinary = super()._pick(skill, at, seconds, excluded | self.practice_exclusions, intent)
        if self.policy == "fixed_diagnostic" and intent in {"diagnose", "practice"} and count < 2:
            for q in self.panel[skill]:
                if q not in excluded and q not in self.notebook and q not in self.seen and self.expected[q] <= seconds:
                    return self._offer(skill, q, "diagnose", at)
        state = self.states.get(skill)
        if (self.policy in FIELD_ARMS and ordinary is not None and intent == "practice"
                and count >= 4 and count % 4 == 0 and state is not None and len(state.passed_items) >= 2
                and not (excluded & self.field_shows)):
            candidates = [q for q in self._bank[skill] if q in self.practice_exclusions
                          and q not in self.seen and q not in self.notebook and q not in excluded
                          and self.expected[q] <= seconds]
            if candidates:
                q = min(candidates, key=lambda q: calibration.stable_order(self.student_id, skill, q))
                return self._offer(skill, q, "calibration", at)
        return ordinary

    def _offer(self, skill, question, intent, at):
        state = self._ability_state(skill, at)
        chance = self._probability(self.core.view(state, at, 1.0), self._item_parameters(question))
        return Offer(skill, question, intent, at, self.expected[question], chance)

    def grade(self, skill, generated, expected):
        recorded = generated.opportunity["opportunity_id"] in self.ledger
        n = super().grade(skill, generated, expected)
        if self.offer.intent == "calibration" and not recorded:
            self.field_shows.add(self.offer.question_id)
            first = generated.events[0] if generated.events else {}
            self.field_observations += first.get("kind") == "submission"
        return n


class ColdStartEpisode(simulate.TrackedUnifiedEpisode):
    def __init__(self, *args):
        super().__init__(*args)
        self.early = defaultdict(Counter)

    def after_study_answer(self, skill, generated):
        offer = self.arm.offer
        if offer.intent == "calibration":
            return
        super().after_study_answer(skill, generated)
        position = self.presentations[skill]
        window = "1–3" if position <= 3 else "4–10" if position <= 10 else "11+"
        row = self.early[window]
        row["shown"] += 1
        first = generated.events[0] if generated.events else {}
        if first.get("kind") == "submission":
            p = min(max(offer.predicted_success, 1e-6), 1 - 1e-6)
            correct = first["is_correct"]
            row["submitted"] += 1
            row["correct"] += correct
            row["brier_sum"] += (p - correct) ** 2
            row["logloss_sum"] -= log(p if correct else 1 - p)


def pilot_case(task):
    release = _STATE[0]
    case_id, assignments = task
    profile, starts, courses, seed = release.env.profiles_by_case[case_id]
    initial = init_skill_states(profile, release.bank, courses, starts, seed)
    rows = []
    for skill, at, references, field in assignments:
        local = release.env._local_scope_skills(skill, initial)
        rows_by_block = []
        for block in (references, field):
            observations = []
            for q in block:
                # Independent diagnostic probes. No question carries feedback into the next probe.
                states = initial | {s: copy(initial[s]) for s in local}
                generated = release.env.present_question(
                    case_id, "calibration_pilot", "assessment", f"pilot/{q}", q, at,
                    300_000, [], [], {}, precomputed_states=states,
                )
                first = generated.events[0] if generated.events else {}
                if first.get("kind") == "submission":
                    observations.append((q, first["is_correct"]))
            rows_by_block.append(tuple(observations))
        rows.append((skill, *rows_by_block))
    return case_id, rows


def build_bank(pool, release, trusted, cfg):
    eligible = {
        skill: sorted((q for q in questions if q in trusted and release.graph.items[q]["format"] in FORMATS),
                      key=lambda q: calibration.stable_order("pilot", q))
        for skill, questions in release.graph.by_skill.items()
    }
    references, field = {}, {}
    for skill, eligible_ids in eligible.items():
        n_field = len(eligible_ids) // 4
        references[skill] = eligible_ids[n_field:]
        field[skill] = eligible_ids[:n_field]

    development = sorted((case for case in release.cases.values()
                          if release.learners[case["learner_id"]] == "development"),
                         key=lambda case: (calibration.stable_order("dev", case["learner_id"]), case["starts_at"]))
    dev_ids = sorted({case["learner_id"] for case in development}, key=lambda x: calibration.stable_order("split", x))
    validation_ids = set(dev_ids[::4])
    slots = Counter()
    assigned = defaultdict(list)
    used = set()
    for case in development:
        case_id, learner = case["case_id"], case["learner_id"]
        for entry in release.entries[case_id]:
            for skill in release.bank.skills_by_course[entry["course_id"]]:
                if (learner, skill) in used or not field.get(skill):
                    continue
                used.add((learner, skill))
                key = skill, learner in validation_ids
                index = slots[key]
                slots[key] += 1
                assigned[case_id].append((
                    skill, lab.parse_utc(entry["entered_at"]),
                    calibration.block(references[skill], index, calibration.PILOT_BLOCK),
                    calibration.block(field[skill], index, calibration.FIELD_BLOCK),
                ))

    train, validation = defaultdict(list), defaultdict(list)
    for case_id, rows in pool.map(pilot_case, assigned.items(), chunksize=2):
        groups = validation if release.cases[case_id]["learner_id"] in validation_ids else train
        for skill, reference, new in rows:
            groups[skill].append((reference, new))

    parameters = {q: item_params.item_params(q, *release.graph.question(q), cfg) for q in trusted}
    pilot_items, promoted_items, field_fits = {}, {}, {}
    losses, promoted_losses = defaultdict(list), defaultdict(list)
    for skill, training in train.items():
        pilot, fitted, promoted, metrics = calibration.fit_skill(training, validation[skill], parameters, cfg)
        pilot_items.update(pilot)
        field_fits.update(fitted)
        promoted_items.update(promoted)
        for (question, name), values in metrics.items():
            losses[name].extend(values)
            if question in promoted:
                promoted_losses[name].extend(values)

    receipt = {
        "train_learners": len(dev_ids) - len(validation_ids),
        "validation_learners": len(validation_ids),
        "training_reference_responses": sum(len(ref) for rows in train.values() for ref, _ in rows),
        "training_provisional_responses": sum(len(new) for rows in train.values() for _, new in rows),
        "validation_provisional_responses": len(losses["empirical"]),
        "reference_items_fitted": len(pilot_items),
        "reference_items_ready": sum(item.ready() for item in pilot_items.values()),
        "provisional_items_reserved": sum(len(items) for items in field.values()),
        "provisional_items_fitted": len(field_fits),
        "provisional_items_promoted": len(promoted_items),
        "validation_brier_all_fitted": {name: fmean(values) for name, values in losses.items() if values},
        "validation_brier_promoted": {name: fmean(values) for name, values in promoted_losses.items() if values},
        "gates": {"min_training_answers": calibration.MIN_ANSWERS, "max_variance": calibration.MAX_VARIANCE,
                  "min_validation_answers_field": 4, "field_brier_no_worse_than": "neutral"},
    }
    reserved = {q for items in field.values() for q in items}
    return pilot_items, promoted_items, reserved, receipt


def run_case(task):
    policy, case_id = task
    release, code, cfg, weights, trusted, pilot, promoted, reserved = _STATE
    code.settings.use("d017")
    case = release.cases[case_id]
    args = (release.graph, release.expected, trusted, code, case_id, lab.parse_utc(case["starts_at"]))
    if policy == "unified":
        arm = simulate.SimulatedLoop(*args, config=cfg, weights=weights)
    else:
        arm = CalibratedLoop(*args, config=cfg, weights=weights, policy=policy,
                             pilot=pilot, field=promoted, reserved=reserved)
    episode = ColdStartEpisode(release, case_id, arm, code.settings.REVIEW_CAP_PER_WEEK)
    result = episode.run()
    result["field_observations"] = getattr(arm, "field_observations", 0)
    result["early"] = dict(episode.early)
    return result


def summarize(rows):
    windows = {}
    for window in ("1–3", "4–10", "11+"):
        counts = Counter()
        for row in rows:
            counts.update(row["early"].get(window, {}))
        n = counts["submitted"]
        windows[window] = {
            "shown": counts["shown"], "unaided_first_submissions": n,
            "accuracy": lab.ratio(counts["correct"], n), "brier": lab.ratio(counts["brier_sum"], n),
            "logloss": lab.ratio(counts["logloss_sum"], n),
        }
    return {
        **simulate.summarize(rows), "study_response_windows": windows,
        "independent_field_responses": sum(row["field_observations"] for row in rows),
    }


def main():
    global _STATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--limit", type=int, help="Limit held-out cases for smoke runs")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1 or (args.limit is not None and args.limit < 1):
        parser.error("worker and case counts must be positive")

    release_dir = simulate.DURABLE_RECALL_RELEASE
    release = lab.Release4x(release_dir, timeline_dir=lab.RELEASE_DIR)
    release.practice_by_band = defaultdict(list)
    trusted = set()
    for q in release.bank.questions:
        if q["split"] == "practice":
            release.practice_by_band[q["skill_id"], q["band"]].append(q)
            if q["answer"] is not None:
                trusted.add(q["id"])
    config_path = lab.RELEASE_DIR / "tuned_irt_config.json"
    tuned = json.loads(config_path.read_text(encoding="utf-8"))
    cfg = Config.from_json(tuned["config"])
    if tuned["calibrated_b"] is not None:
        raise ValueError("Expected the authored-difficulty baseline preset")
    code = simulate.load_integration()
    cases = [case["case_id"] for case in release.cases.values()
             if release.learners[case["learner_id"]] == "evaluation"][:args.limit]

    fork = multiprocessing.get_context("fork")
    _STATE = (release,)
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=fork) as pool:
        pilot, promoted, reserved, receipt = build_bank(pool, release, trusted, cfg)
    print(f"Calibration ready: {receipt}", flush=True)

    _STATE = release, code, cfg, tuple(tuned["fsrs_weights"]), trusted, pilot, promoted, reserved
    all_rows = {}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=fork) as pool:
        for policy in ARMS:
            rows = list(pool.map(run_case, ((policy, case) for case in cases), chunksize=2))
            all_rows[policy] = rows
            print(f"Finished {policy}: {len(rows)} cases", flush=True)

    report = {
        "dataset": release.manifest["dataset_id"], "dataset_version": release.manifest["dataset_version"],
        "manifest_sha256": lab.digest(release_dir / "manifest.json"),
        "timeline_manifest_sha256": lab.digest(lab.RELEASE_DIR / "manifest.json"),
        "irt_config_sha256": lab.digest(config_path), "integration_ref": simulate.INTEGRATION_REF,
        "split": "evaluation", "calibration": receipt,
        "arms": {policy: summarize(rows) for policy, rows in all_rows.items()},
        "paired_vs_unified": {
            policy: {kind: lab.paired_delta(rows, all_rows["unified"], kind) for kind in lab.CHECKPOINTS}
            for policy, rows in all_rows.items() if policy != "unified"
        },
        "paired_vs_provisional": {
            "fixed_diagnostic": {
                kind: lab.paired_delta(all_rows["fixed_diagnostic"], all_rows["provisional_practice"], kind)
                for kind in lab.CHECKPOINTS
            },
        },
        "paired_pilot_vs_authored_restricted": {
            kind: lab.paired_delta(all_rows["balanced_pilot"], all_rows["authored_restricted"], kind)
            for kind in lab.CHECKPOINTS
        },
    }
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
