"""Write a traceable update on independent follow-up experiments."""

import json
from pathlib import Path

ROOT = Path(__file__).parent


def read(name):
    return json.loads((ROOT / name).read_text())


def render():
    real = read("results_composite_score_replay.json")
    ablation = read("results_ablation_followup.json")
    review = read("results_review_followup.json")
    fidelity = read("results_simulator_followup.json")
    proof = read("results_proof_matrix_precision.json")
    lines = [
        "# Additional experiment results",
        "",
        "These are research comparisons. The provided logs do not establish all first-answer, "
        "assistance, chronology or independent mastery semantics. Synthetic worlds remain unvalidated "
        "for learning and counterfactual policies.",
        "",
        "## ASSISTments composite-score replay",
        "",
        f"The input scan covered {real['source_counts']['source_rows']:,} source rows. "
        f"The deterministic sample contributed {real['evaluation']['test_learners']} held-out learners; "
        "score 1 is predicted against any lower recorded score, including partial credit or assistance. "
        "This is a composite operational outcome, not independent mastery.",
        "",
        "| Model | Test events | Brier | Log loss |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, row in real["evaluation"]["metrics"].items():
        lines.append(f"| {name} | {row['n']} | {row['brier']:.4f} | {row['log_loss']:.4f} |")
    lines += [
        "",
        "## FORGET-SE feature ablation",
        "",
        "Item statistics were cross-fitted on training learners, models chosen on development learners, "
        "and results evaluated on held-out learners. The source ordering and score semantics remain unverified.",
        "",
        "| Model | Test events | Brier | Log loss |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, arm in ablation["arms"].items():
        row = arm["test"]
        lines.append(f"| {name} | {row['n']} | {row['brier']:.4f} | {row['log_loss']:.4f} |")
    lines += [
        "",
        f"There were {ablation['counts']['splits']['test']['learners']} test learners and "
        f"{ablation['counts']['splits']['test']['item_groups']['reserved']} reserved-item test observations. "
        "See the JSON receipt for paired learner-bootstrap intervals and item-stratum outcomes.",
        "",
        "## Mastery-gate stress test",
        "",
        f"The expanded fixed-path proof comparison uses {len(proof['seeds'])} seeds and "
        f"{proof['learners_per_world_per_seed']} learners in each world per seed. "
        "Its true/false labels use a synthetic fresh-item criterion, not actual mastery. "
        "Worlds with no simulated masters have undefined coverage; see the full receipt.",
        "",
        "| World | Gate | Proofs | False-proof fraction | Coverage |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for world, arms in proof["by_world"].items():
        for name, row in arms.items():
            false_fraction = row["false_proof_fraction"]
            coverage = row["coverage"]
            false_text = f"{false_fraction:.4f}" if false_fraction is not None else "undefined"
            coverage_text = f"{coverage:.4f}" if coverage is not None else "undefined"
            lines.append(f"| {world} | {name} | {row['proofs']} | {false_text} | {coverage_text} |")
    lines += [
        "",
        "False-proof fraction is the proportion of issued proofs below the chosen synthetic "
        "reference threshold; coverage is the proportion of simulated reference masters issued proof. "
        "See the JSON for counts and intervals; these controls are not a verified M00–M17 mapping.",
        "",
        "## Review-policy follow-up",
        "",
        f"FSRS scale was selected from {len(review['fit']['candidates'])} values on separate "
        f"training seeds; the selected scale was {review['fit']['scale']}. Only scale was fitted, "
        "not the full FSRS weights. The historical D017 transition is approximated with simplified "
        "eligibility and remediation. Test results use separate seeds; due-only and matched-spend "
        "conditions are reported separately in the JSON receipt.",
        "",
        "| Mode | World | Memory | Policy | Fresh accuracy | 95% paired difference vs D017 |",
        "| --- | --- | --- | --- | ---: | ---: |",
    ]
    for row in review["summary"]:
        interval = row["fresh_accuracy_difference_vs_d017"]["ci95"]
        lines.append(
            f"| {row['mode']} | {row['family']} | {row['memory']} | {row['policy']} | "
            f"{row['fresh_accuracy']['mean']:.4f} | {interval[0]:+.4f} to {interval[1]:+.4f} |"
        )
    lines += [
        "",
        "## Synthetic fidelity",
        "",
        f"The development-only comparison selected the **{fidelity['selected_generator']}** "
        "empirical bag generator. This is selection among available approximations, not proof of "
        "temporal, intervention or causal fidelity. Held-out observations and the comparison criteria "
        "are in the JSON receipt.",
        "",
        "The remaining work and external evidence limitations are tracked in `COVERAGE.md`. "
        "No production winner or completed real-student validation is claimed.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "FOLLOWUP_RESULTS.md").write_text(render())
    print("Wrote follow-up comparison")
