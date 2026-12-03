"""Evaluate the existing difficulty fitter with the independent learner release."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from statistics import fmean, median
from types import SimpleNamespace

from experiments.prototype_2 import belief, calibrate, item_params, memory
from experiments.prototype_2.config import Config

from .run_release import (
    BANK, CHECKPOINTS, RELEASE, Episode, IrtArm, Release, digest, group, paired_accuracy, parse_utc,
    read_jsonl, run_matched, summarize,
)

FROZEN = Path(__file__).with_name("results_learner_release.json")


class CalibratedIrt(IrtArm):
    def __init__(self, graph, case, cfg, weights, fitted):
        super().__init__(graph, case, cfg, weights)
        if fitted:
            seeds = self.core.items.seeds
            self.core.items = item_params.ItemBank(2, fitted, seeds, self.core.items.on_missing)


class TraceIrt(CalibratedIrt):
    def __init__(self, graph, case, cfg, weights, fitted):
        super().__init__(graph, case, cfg, weights, fitted)
        self.practice_rows = {}
        self.holdout_rows = {}

    def apply_answer(self, skill, event):
        row = super().apply_answer(skill, event)
        # Keep first encounters with practice items, with a clean scored answer.
        if event.question_id not in self.seen and not event.not_covered:
            if row["independent_recall"] and row["weight"] > 0:
                self.practice_rows[event.event_id] = row
        return row

    def predict_heldout(self, question, submission):
        skill = question["skill_id"]
        at = parse_utc(submission["occurred_at"])
        learner = self.profile["id"]
        state = self.states.get(skill) or self.core.new_state(learner, skill, at, self.context, self.fsrs)
        item = item_params.item_params(
            question["id"], question["difficulty"], question["format"], len(question["options"] or ()), self.cfg,
        )
        self.holdout_rows[submission["event_id"]] = {
            "question_id": question["id"], "p_before": belief.p_right(state.theta, item.a, item.b, item.c),
            "y": int(submission["is_correct"]),
        }


class ReferenceTrace:
    def __init__(self, release):
        self.release = release
        self.sessions = group(read_jsonl(RELEASE / "sessions.jsonl"), "case_id")
        self.opportunities = group(read_jsonl(RELEASE / "opportunities.jsonl"), "session_id")
        self.events = group(read_jsonl(RELEASE / "events.jsonl"), "opportunity_id")

    def replay(self, cid, cfg, weights, fitted=None, *, include_holdout=False):
        arm = TraceIrt(self.release.graph, self.release.cases[cid], cfg, weights, fitted)
        entries = iter(sorted(self.release.entries[cid], key=lambda e: e["entered_at"]))
        entry = next(entries, None)
        for session in sorted(self.sessions[cid], key=lambda s: s["started_at"]):
            practice = session["kind"] == "study"
            if not practice and not include_holdout:
                continue
            for opp in sorted(self.opportunities[session["session_id"]], key=lambda o: o["presented_at"]):
                while entry is not None and entry["entered_at"] <= opp["presented_at"]:
                    arm.enter([entry])
                    entry = next(entries, None)
                qid = opp["question_id"]
                question = self.release.bank.question_by_id[qid]
                events = sorted(self.events.get(opp["opportunity_id"], ()), key=lambda event: event["event_index"])
                if practice:
                    arm.grade(question["skill_id"], SimpleNamespace(
                        opportunity=opp, events=events, closed_at=parse_utc(opp["closed_at"]),
                    ), self.release.expected[qid])
                else:
                    for submission in events:
                        assert submission["kind"] == "submission" and submission["attempt_number"] == 1
                        arm.predict_heldout(question, submission)
        return arm


def fit_difficulty(trace, case_ids, cfg, weights):
    answers = defaultdict(list)
    for cid in case_ids:
        arm = trace.replay(cid, cfg, weights)
        for row in arm.practice_rows.values():
            var = memory.var_eff(row["var_before"], row["recall_before"], cfg) + cfg.process_noise
            answers[row["question_id"]].append(calibrate.Answer(
                row["theta_before"], min(cfg.var_max, var), row["y"], row["weight"], row["a"], row["c"],
            ))
    assert answers and answers.keys() <= trace.release.graph.items.keys()
    seeds = {qid: item_params.to_b(q["difficulty"], cfg) for qid, q in trace.release.graph.items.items()}
    raw = {
        qid: (*calibrate.item_update(b, cfg.item_var0, answers.get(qid, []), cfg), len(answers.get(qid, [])))
        for qid, b in seeds.items()
    }
    anchored, shift = calibrate.anchor(raw, seeds)
    assert math.isclose(fmean(b - seeds[qid] for qid, (b, _, _) in anchored.items()), 0.0, abs_tol=1e-12)
    details = {
        qid: {"seed": seeds[qid], "fitted": b, "variance": var, "answers": count}
        for qid, (b, var, count) in anchored.items()
    }
    meta = {
        "responses": sum(map(len, answers.values())), "items_with_responses": len(answers),
        "practice_items": len(seeds), "median_responses_per_item": median(row["answers"] for row in details.values()),
        "mean_absolute_shift": fmean(abs(row["fitted"] - row["seed"]) for row in details.values()),
        "anchor_shift": shift,
        "by_seed_band": {
            band: {"questions": len(rows),
                   "mean_shift": fmean(r["fitted"] - r["seed"] for r in rows),
                   "median_n": median(r["answers"] for r in rows)}
            for band, rows in group(
                ({**row, "band": trace.release.graph.items[qid]["band"]} for qid, row in details.items()), "band"
            ).items()
        },
        "items": details,
    }
    return {qid: b for qid, (b, _, _) in anchored.items()}, meta


def probability_metrics(observations):
    bins = defaultdict(list)
    losses = []
    for p, y in observations:
        p = min(1.0 - 1e-9, max(1e-9, p))
        bins[min(9, int(p * 10))].append((p, y))
        losses.append(-math.log(p if y else 1.0 - p))
    bin_summary = {
        str(k): {"n": len(rows), "predicted": fmean(p for p, _ in rows), "observed": fmean(y for _, y in rows)}
        for k, rows in sorted(bins.items())
    }
    return {
        "n": len(observations), "log_loss": fmean(losses),
        "brier": fmean((p - y) ** 2 for p, y in observations),
        "calibration_error_10_bins": sum(r["n"] * abs(r["predicted"] - r["observed"]) for r in bin_summary.values())
        / len(observations),
        "bin_summary": bin_summary,
    }


def compare_predictions(trace, case_ids, cfg, weights, fitted, *, candidate_cfg=None):
    comparisons = defaultdict(list)
    for cid in case_ids:
        case = trace.release.cases[cid]
        original = trace.replay(cid, cfg, weights, include_holdout=True)
        changed = trace.replay(cid, candidate_cfg or cfg, weights, fitted, include_holdout=True)
        for kind in ("practice_rows", "holdout_rows"):
            left, right = getattr(original, kind), getattr(changed, kind)
            assert left.keys() == right.keys()
            for event_id, initial in left.items():
                updated = right[event_id]
                assert initial["y"] == updated["y"] and initial["question_id"] == updated["question_id"]
                comparisons[kind].append((
                    case["learner_id"], trace.release.bank.question_by_id[initial["question_id"]]["format"],
                    initial["p_before"], updated["p_before"], initial["y"],
                ))
    return {kind: {
        "overall": paired_prediction_metrics(rows),
        "by_format": {fmt: paired_prediction_metrics([row for row in rows if row[1] == fmt])
                      for fmt in sorted({r[1] for r in rows})},
    } for kind, rows in sorted(comparisons.items())}


def paired_prediction_metrics(rows):
    seed = probability_metrics([(p, y) for _, _, p, _, y in rows])
    fitted = probability_metrics([(p, y) for _, _, _, p, y in rows])
    clusters = defaultdict(list)
    for learner, _, p, q, y in rows:
        left, right = (p, q) if y else (1.0 - p, 1.0 - q)
        clusters[learner].append(math.log(max(1e-9, left)) - math.log(max(1e-9, right)))
    totals = [(sum(values), len(values)) for values in clusters.values()]
    rng = Random(211)
    intervals = []
    for _ in range(2000):
        sample = rng.choices(totals, k=len(totals))
        intervals.append(sum(loss for loss, _ in sample) / sum(n for _, n in sample))
    intervals.sort()
    return {
        "seed": seed, "calibrated": fitted,
        "calibrated_minus_seed_log_loss": fitted["log_loss"] - seed["log_loss"],
        "paired_log_loss_interval_95": [intervals[49], intervals[1949]],
    }


def closed_loop(release, cases, cfg, weights, fitted, review_cap, *, matched, candidate_cfg=None):
    by_arm = {"seed": [], "calibrated": []}
    for i, cid in enumerate(cases, 1):
        case = release.cases[cid]
        pair = {
            name: Episode(release, cid, CalibratedIrt(release.graph, case, settings, weights, bank), review_cap)
            for name, settings, bank in (("seed", cfg, None), ("calibrated", candidate_cfg or cfg, fitted))
        }
        records = run_matched(pair) if matched else {name: ep.run() for name, ep in pair.items()}
        assert records["seed"]["budget_ms"] == records["calibrated"]["budget_ms"]
        for name, record in records.items():
            by_arm[name].append(record)
        if i % 24 == 0 or i == len(cases):
            print(f"{'Equal question count' if matched else 'Same study windows'}: {i}/{len(cases)} case pairs", flush=True)
    return {
        "arms": {name: summarize(rows) for name, rows in by_arm.items()},
        "calibrated_minus_seed_paired": {
            k: paired_accuracy(by_arm["calibrated"], by_arm["seed"], k) for k in CHECKPOINTS
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    frozen = json.loads(FROZEN.read_text())
    manifest_sha = digest(RELEASE / "manifest.json")
    if frozen["release_manifest_sha256"] != manifest_sha:
        raise ValueError("The previously fitted FSRS weights belong to a different learner release.")
    cfg = Config.from_json(frozen["prototype2_config"])
    weights = frozen["fsrs_development"]["active"]
    cap = frozen["review_cap_per_week"]
    release = Release()
    cases = {
        split: [cid for cid, c in release.cases.items() if release.learners[c["learner_id"]] == split]
        for split in ("development", "evaluation")
    }
    if args.smoke:
        cases = {split: ids[:2] for split, ids in cases.items()}
    trace = ReferenceTrace(release)
    fitted, meta = fit_difficulty(trace, cases["development"], cfg, weights)
    print(f"Fitted {meta['items_with_responses']} practice items on {meta['responses']} first, clean responses", flush=True)
    prediction = compare_predictions(trace, cases["evaluation"], cfg, weights, fitted)
    print("Completed paired prediction comparisons on the fixed evaluation trace", flush=True)
    runs = {key: closed_loop(release, cases["evaluation"], cfg, weights, fitted, cap, matched=matched)
            for key, matched in (("same_windows", False), ("matched_presentations", True))}
    if not args.smoke and runs["same_windows"]["arms"]["seed"] != frozen["runs"]["same_windows"]["arms"]["irt_fsrs"]:
        raise ValueError("The original IRT comparison did not reproduce. Check the runtime and code revisions.")
    out = {
        "smoke": args.smoke, "release_manifest_sha256": manifest_sha, "frozen_benchmark_sha256": digest(FROZEN),
        "source_sha256": {name: digest(Path(__file__).with_name(name)) for name in (
            "arms.py", "run_release.py", "calibrate_release.py",
        )},
        "fitter_sha256": digest(Path(calibrate.__file__)),
        "reference_bank_sha256": digest(BANK / "questions.jsonl"),
        "config": cfg.to_json(), "fsrs_weights": weights, "review_cap_per_week": cap,
        "cases_by_split": {k: len(v) for k, v in cases.items()},
        "learners_by_split": {k: len({release.cases[c]["learner_id"] for c in v}) for k, v in cases.items()},
        "fit": meta, "prediction": prediction, "closed_loop": runs,
    }
    args.out.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
