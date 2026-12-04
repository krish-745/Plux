"""Render the recorded synthetic memory-policy follow-up."""

import json
from pathlib import Path

ROOT = Path(__file__).parent


def render():
    data = json.loads((ROOT / "results_review_memory_followup.json").read_text())
    real = json.loads((ROOT / "results_temporal_real_followup.json").read_text())
    lines = [
        "# Fitted memory-policy follow-up",
        "",
        "These comparisons use simulated learners only. The generators have not been validated "
        "for real learning or counterfactual scheduling. The D017 arm is an approximation.",
        "",
        f"Models were fitted on {data['training_repeat_events']:,} fixed-schedule repeat events; "
        f"regularization was chosen on {data['development_repeat_events']:,} repeat events from different seeds. "
        f"The test has {len(data['test_seeds'])} separate seeds per world and memory form.",
        "",
        "The HLR-style model uses Bernoulli loss and the logistic model uses elapsed time and past item outcomes. "
        "A policy schedules the first integer day predicted at or below 0.7 recall, with a bounded horizon. "
        "The threshold is illustrative. Due-only uses the same available budget; matched-spend forces early "
        "reviews when necessary. The controls assume equal activity costs and simplified remediation.",
        "",
        "| Mode | World | Memory | Policy | Fresh accuracy | Difference vs D017 (95% paired interval) | Spend |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for row in data["summary"]:
        lo, hi = row["fresh_accuracy_difference_vs_d017"]["ci95"]
        lines.append(
            f"| {row['mode']} | {row['family']} | {row['memory']} | {row['policy']} | "
            f"{row['fresh_accuracy']['mean']:.4f} | {lo:+.4f} to {hi:+.4f} | {row['spent']['mean']:.1f} |"
        )
    lines += [
        "",
        "Intervals resample paired test seeds within each world; they do not account for uncertainty "
        "about the simulator. Full parameters, burden and backlog metrics are in "
        "`results_review_memory_followup.json`.",
        "",
        "## Real-data repeat-score forecasting",
        "",
        f"A deterministic 1-in-{real['sample_modulus']} learner sample of the ASSISTments archive "
        f"produced {real['evaluation']['partitions']['test']['repeat_events']} held-out repeat events "
        f"from {real['evaluation']['partitions']['test']['learners_with_repeats']} learners. "
        "The target is a recorded score of one, not verified unassisted first-answer recall. "
        "Train, development and test learners are disjoint; regularization is chosen on development. "
        "The multiscale model uses DAS3H-inspired skill time-window counts, not full DAS3H.",
        "",
        "| Model | Test events | Brier | Log loss |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, row in real["evaluation"]["test_metrics"].items():
        lines.append(f"| {name} | {row['n']} | {row['brier']:.4f} | {row['log_loss']:.4f} |")
    lines += [
        "",
        "Timestamps have unknown timezone and may be inaccurate; score semantics, selection into "
        "repeat practice, missing histories and a small learner sample limit interpretation. "
        "The model comparison is observational and cannot show scheduling or learning effects. "
        "See `results_temporal_real_followup.json` for learner-bootstrap intervals, selections and counts.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "MEMORY_FOLLOWUP_RESULTS.md").write_text(render())
