"""Render the added predictive, calibration, proof, routing and review comparisons."""

import json
from pathlib import Path

ROOT = Path(__file__).parent


def load(name):
    return json.loads((ROOT / name).read_text())


def render():
    trajectory = load("results_belief_trajectory.json")["evaluation"]
    calibration = load("results_calibration_next.json")
    proof = load("results_glicko_benchmark.json")
    routing = load("results_routing_next.json")
    review = load("results_review_next.json")
    integrated = load("results_integrated_extension.json")
    lines = [
        "# Additional five-step comparison",
        "",
        "These are exploratory research results, not real-student learning, validated mastery or production "
        "recommendations. Follow the links to the full matrices, which contain additional combinations.",
        "",
        "## Fixed-log prediction by prior answers",
        "",
        f"The FORGET-SE evaluation contains {trajectory['test_events']} observations from "
        f"{trajectory['test_learners']} held-out learners. Numeric ordering and response semantics are "
        "unverified. Later rows contain only learners and skill sequences that continued that long.",
        "",
        "| Prior answers | Model | Events | Brier | Log loss |",
        "| ---: | --- | ---: | ---: | ---: |",
    ]
    for row in trajectory["by_prior_answers"]:
        lines.append(
            f"| {row['prior_answers']} | {row['model']} | {row['events']} | {row['brier']:.4f} | "
            f"{row['log_loss']:.4f} |"
        )
    lines += [
        "",
        "Lower Brier and log loss are better. The JSON receipt includes paired learner-bootstrap "
        "intervals; optional event telemetry contains pseudonyms and must be treated as sensitive.",
        "",
        "## Synthetic item calibration",
        "",
        "Each of five seeds uses 360 pilot responses, balanced item exposures and 1,000 separate "
        "evaluation responses. The posterior integrates the assumed pre-answer ability uncertainty; "
        "slopes, guessing and the ability scale are treated as known.",
        "",
        "| Pilot | Difficulty RMSE | Holdout Brier | Interval coverage |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, row in calibration["aggregate"].items():
        lines.append(f"| {name} | {row['difficulty_rmse']:.4f} | {row['brier']:.4f} | {row['interval_coverage']:.4f} |")
    lines += [
        "",
        "Five seeds and six items do not establish reliable real-data coverage or superiority.",
        "",
        "## Synthetic proof-gate comparison",
        "",
        "Three seeds and 500 learners per seed/world. The below-reference fraction is conditional on "
        "issuing a proof; coverage uses a different denominator. Reference labels are a synthetic "
        "fresh-item threshold, not actual mastery. Zero proofs make the fraction undefined.",
        "",
        "| World | Gate | Proofs | Below-reference fraction | Coverage |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for world, group in proof["by_world"].items():
        for name, row in group.items():
            false = row["false_proof_fraction"]
            cov = row["coverage"]
            false = f"{false:.4f}" if false is not None else "undefined"
            cov = f"{cov:.4f}" if cov is not None else "undefined"
            lines.append(f"| {world} | {name} | {row['proofs']} | {false} | {cov} |")
    lines += [
        "",
        "Prototype controls replay checked-in belief and mastery functions on proof-only inputs; "
        "the unconstrained version omits the two-family bar. They do not verify deployment. "
        "The Glicko-style gate is an educational adaptation, not Glicko-2.",
        "",
        "## Synthetic practice routing",
        "",
        "Seven policies use matched action counts. The fixed-gain world ignores item difficulty when "
        "updating learning, so identical learning outcomes are structurally expected; the separate "
        "difficulty-sensitive mechanism is a hand-specified, unvalidated sensitivity analysis. "
        "Intervals resample only three seed means per condition.",
        "",
        "| World | Memory | Gain | Policy | Learners | Fresh accuracy | Paired 95% interval vs fixed |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for row in routing["summary"]:
        lo, hi = row["paired_difference_seed_bootstrap_95"]
        lines.append(
            f"| {row['family']} | {row['memory']} | {row['mechanism']} | {row['policy']} | "
            f"{row['learners']} | {row['fresh_accuracy']:.4f} | {lo:+.4f} to {hi:+.4f} |"
        )
    lines += [
        "",
        "## Synthetic review selection",
        "",
        "Six policies use separate fit, development and test seeds. Due-only matches the available "
        "budget; matched-spend fills unused slots with early review. FSRS uses a different recall target, "
        "and D017 and remediation are approximations.",
        "",
        "| Mode | World | Memory | Policy | Fresh accuracy | Spend | Paired 95% interval vs D017 |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for row in review["summary"]:
        lo, hi = row["fresh_accuracy_difference_vs_d017"]["ci95"]
        lines.append(
            f"| {row['mode']} | {row['family']} | {row['memory']} | {row['policy']} | "
            f"{row['fresh_accuracy']['mean']:.4f} | {row['spent']['mean']:.1f} | {lo:+.4f} to {hi:+.4f} |"
        )
    lines += [
        "",
        "## Full existing experiment matrices",
        "",
        f"- [All {integrated['counts']['arms']} additional integrated configurations]"
        "(ADDITIONAL_CONFIGURATIONS.md), using the new proof controls.",
        "- [All 2,940 integrated configurations](ALL_CONFIGURATIONS.md) and "
        "[factorial results and limitations](FACTORIAL_RESULTS.md).",
        "- [Real and synthetic follow-up comparisons](FOLLOWUP_RESULTS.md).",
        "- [Memory-model follow-up](MEMORY_FOLLOWUP_RESULTS.md).",
        "- [Remaining coverage and validation gaps](COVERAGE.md).",
        "",
    ]
    return "\n".join(lines)


def render_integrated():
    data = load("results_integrated_extension.json")
    lines = [
        "# Additional integrated configurations",
        "",
        f"{data['counts']['arms']} combinations, each evaluated on {data['counts']['scenarios_per_arm']} "
        f"toy world/seed scenarios ({data['counts']['runs']} runs). "
        "These exploratory uncalibrated simulations do not establish real-student learning or a production winner. "
        "Question-dependent learning gain is absent in these historical world variants.",
        "",
        "| Routing | Belief | Calibration | Proof | Review | Fresh accuracy | Expected fresh accuracy | "
        "Online Brier | Proofs | Below toy cutoff |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in data["summaries"]:
        arm = row["arm"]
        lines.append(
            f"| {arm['routing']} | {arm['belief']} | {arm['calibration']} | {arm['proof']} | {arm['review']} | "
            f"{row['fresh_accuracy']:.4f} | {row['fresh_expected_accuracy']:.4f} | {row['online_brier']:.4f} | "
            f"{row['first_proofs']} | {row['first_proofs_below_toy_cutoff']} |"
        )
    lines += [
        "",
        "The full definitions and limitations are in `results_integrated_extension.json`. "
        "This table has no uncertainty intervals and should not be ranked as a confirmatory test.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "ADDITIONAL_COMPARISON.md").write_text(render())
    (ROOT / "ADDITIONAL_CONFIGURATIONS.md").write_text(render_integrated())
