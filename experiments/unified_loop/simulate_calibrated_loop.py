"""Replay adaptive pickers against the independent learner environment."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from multiprocessing import get_context
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from statistics import median

from experiments.prototype_2 import item_params
from experiments.prototype_2.config import Config
from experiments.prototype_2.simulated_learner_suite_4x import benchmark_4x as lab, handoff_data
from experiments.unified_loop import evaluate_handoff, simulate, simulate_cold_start, simulate_diagnostic_loop
from experiments.unified_loop import readiness_loop

ARMS = ("neutral_irt", "neutral_lkt_to_irt", "calibrated_irt", "calibrated_lkt_to_irt")
STAGED_ARMS = ("staged_irt", "staged_lkt_only", "readiness_lkt_to_irt", "evidence_lkt_to_irt")
_STATE = None


class SealedAssessment:
    """Public item metadata and the frozen difficulty version are the only scoring inputs."""

    def predict_prob(self, question, at):
        qid = question["id"]
        if qid in self.graph.items:
            return super().predict_prob(question, at)
        state = self._ability_state(question["skill_id"], at)
        item = item_params.item_params(qid, question["difficulty"], question["format"],
                                      len(question["options"] or ()), self.cfg)
        return self._probability(self.core.view(state, at, 1.0), replace(item, b=self.core.items.b(qid)))


class PlainLoop(SealedAssessment, simulate.SimulatedLoop):
    pass


class LktLoop(SealedAssessment, simulate_diagnostic_loop.DiagnosticLoop):
    pass


def run_case(task):
    policy, case_id = task
    release, code, cfg, weights, trusted, snapshot, coefficients = _STATE
    code.settings.use("d017")
    case = release.cases[case_id]
    args = (release.graph, release.expected, trusted, code, case_id, lab.parse_utc(case["starts_at"]))
    version = "calibrated" if policy.startswith("calibrated") else "neutral"
    calibrated = snapshot if version == "calibrated" else {}
    if policy in {"readiness_lkt_to_irt", "evidence_lkt_to_irt", "staged_lkt_only"}:
        loop = readiness_loop.ReadinessLoop(
            *args, config=cfg, weights=weights, snapshot=snapshot, fitted=coefficients,
            handoff={"readiness_lkt_to_irt": "precision", "evidence_lkt_to_irt": "evidence",
                     "staged_lkt_only": "off"}[policy],
        )
    elif policy == "staged_irt":
        loop = readiness_loop.StagedLoop(*args, config=cfg, weights=weights, snapshot=snapshot)
    elif policy.endswith("_to_irt"):
        loop = LktLoop(*args, config=cfg, weights=weights, calibrated_b=calibrated,
                       opening="lkt", fitted={"lkt": coefficients[version]})
    else:
        loop = PlainLoop(*args, config=cfg, weights=weights, calibrated_b=calibrated)
    # The legacy seed fallback uses authored difficulty. Explicit neutral seeds prevent that here.
    loop.core.items.seeds.update(dict.fromkeys(release.bank.question_by_id, 0.0))
    episode = simulate_cold_start.ColdStartEpisode(release, case_id, loop, code.settings.REVIEW_CAP_PER_WEEK)
    row = episode.run()
    row.update(early=dict(episode.early), field_observations=0,
               opening_questions=getattr(loop, "starter_picks", 0),
               completed_openings=sum(n == 4 for n in getattr(loop, "accepted", {}).values()))
    if policy in STAGED_ARMS:
        row["handoff"] = dict(loop._audit)
        row["handoff_forecasts"] = dict(getattr(loop, "forecasts", {}))
    return row


def summarize(rows, snapshot):
    summary = {
        **simulate_cold_start.summarize(rows),
        "opening_questions": sum(row["opening_questions"] for row in rows),
        "completed_openings": sum(row["completed_openings"] for row in rows),
        "assessment_by_item_status": {
            kind: {
                bucket: lab.assess_summary([
                    item for row in rows for item in row["assessment"].values()
                    if item["kind"] == kind and (item["question_id"] in snapshot) == (bucket == "calibrated")
                ]) for bucket in ("calibrated", "unready_or_cold")
            } for kind in ("final", "delayed")
        },
    }
    if "handoff" in rows[0]:
        audit, forecasts = Counter(), defaultdict(Counter)
        for row in rows:
            audit.update(row["handoff"])
            for phase, values in row["handoff_forecasts"].items():
                forecasts[phase].update(values)
        summary["handoff"] = {
            **audit, "cases_with_switch": sum(bool(row["handoff"].get("switched_skills")) for row in rows),
            "mean_clean_calibrated_answers_at_switch": lab.ratio(
                audit["clean_at_switch_total"], audit["switched_skills"]),
            "mean_days_at_switch": lab.ratio(audit["days_at_switch_total"], audit["switched_skills"]),
            "paired_forecasts_on_unaided_practice": {
                phase: {"n": error["n"], "lkt_brier": error["lkt"] / error["n"],
                        "irt_brier": error["irt"] / error["n"]}
                for phase, error in forecasts.items()
            },
        }
    return summary


def main():
    global _STATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoff-results", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=handoff_data.DESTINATION)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--readiness-handoff", action="store_true",
                        help="Also compare a delayed calibration release and readiness-gated routing")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1 or (args.limit is not None and args.limit < 1):
        parser.error("counts must be positive")
    receipt = json.loads(args.handoff_results.read_text())
    manifest, data = evaluate_handoff.load_release(args.data)
    release_path = simulate.DURABLE_RECALL_RELEASE
    tuned_path = lab.RELEASE_DIR / "tuned_irt_config.json"
    if (receipt["manifest_sha256"] != lab.digest(args.data / "manifest.json")
            or receipt["irt_config_sha256"] != lab.digest(tuned_path)
            or manifest["source_manifest_sha256"] != lab.digest(release_path / "manifest.json")
            or manifest["seed"] != handoff_data.SEED
            or manifest["generator_sha256"] != lab.digest(Path(handoff_data.__file__))):
        raise ValueError("The frozen calibration, generator, and replay release do not match")

    release = lab.Release4x(release_path, timeline_dir=lab.RELEASE_DIR)
    private_bank = deepcopy(release.bank)
    handoff_data.assign_hidden_difficulty(private_bank)
    release.env.bank = private_bank

    timings = defaultdict(list)
    for panel in data["development"]:
        for row in panel["history"]:
            if row["active_ms"]:
                fmt = release.bank.question_by_id[row["question"]]["format"]
                timings[fmt].append(row["active_ms"] / 1_000)
    medians = {fmt: median(values) for fmt, values in timings.items()}
    release.expected = {q: medians[public["format"]] for q, public in release.graph.items.items()}
    release.practice_by_band = defaultdict(list)
    trusted = set()
    for q in release.bank.questions:
        if q["split"] == "practice":
            release.practice_by_band[q["skill_id"], q["band"]].append(q)
            if q["answer"] is not None:
                trusted.add(q["id"])
    tuned = json.loads(tuned_path.read_text())
    snapshot = {q: item["difficulty"] for q, item in receipt["item_snapshot"].items()}
    _STATE = release, simulate.load_integration(), Config.from_json(tuned["config"]), tuple(
        tuned["fsrs_weights"]
    ), trusted, snapshot, receipt["count_coefficients"]
    cases = [case["case_id"] for case in release.cases.values()
             if release.learners[case["learner_id"]] == "evaluation"][:args.limit]
    runs = {}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=get_context("fork")) as pool:
        for arm in (*ARMS, *STAGED_ARMS) if args.readiness_handoff else ARMS:
            runs[arm] = list(pool.map(run_case, ((arm, case) for case in cases), chunksize=2))
            print(f"Finished {arm}: {len(cases)} cases", flush=True)
    paired = {}
    comparisons = (
        ("calibrated_irt", "neutral_irt"),
        ("calibrated_lkt_to_irt", "neutral_lkt_to_irt"),
        ("calibrated_lkt_to_irt", "calibrated_irt"),
        ("neutral_lkt_to_irt", "neutral_irt"),
    )
    if args.readiness_handoff:
        comparisons += tuple(
            (candidate, base) for candidate in ("readiness_lkt_to_irt", "evidence_lkt_to_irt")
            for base in ("staged_irt", "staged_lkt_only", "calibrated_irt", "calibrated_lkt_to_irt")
        ) + (("evidence_lkt_to_irt", "readiness_lkt_to_irt"),)
    for test, base in comparisons:
        paired[f"{test}_minus_{base}"] = {
            kind: lab.paired_delta(runs[test], runs[base], kind) for kind in ("final", "delayed")
        }
    report = {
        "handoff_results_sha256": lab.digest(args.handoff_results),
        "manifest_sha256": receipt["manifest_sha256"], "integration_ref": simulate.INTEGRATION_REF,
        "timing_medians_from_development": medians, "calibrated_items": len(snapshot),
        "arms": {arm: summarize(rows, snapshot) for arm, rows in runs.items()}, "paired": paired,
    }
    if args.readiness_handoff:
        report["readiness_policy"] = {
            "calibration_release_day": readiness_loop.RELEASE_DAY,
            "min_clean_calibrated_items": readiness_loop.MIN_CLEAN_CALIBRATED,
            "min_fresh_calibrated_items": readiness_loop.MIN_FRESH_CALIBRATED,
            "precision_variant_max_ability_variance": readiness_loop.MAX_ABILITY_VARIANCE,
        }
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
