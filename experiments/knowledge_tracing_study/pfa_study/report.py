"""Render the PFA-only experiment results."""

import json
from pathlib import Path

ROOT = Path(__file__).parent


def render():
    real = json.loads((ROOT / "results_pfa.json").read_text())
    assist = json.loads((ROOT / "results_assist_pfa.json").read_text())
    sections = [("FORGET-SE", real["real"]), ("ASSISTments composite score", assist["evaluation"])]
    sections += [("Synthetic seed " + seed, data) for seed, data in real["synthetic"].items()]
    lines = [
        "# PFA algorithm: implementation and results",
        "",
        "This study evaluates PFA only. Pooled PFA and PFA with regularized skill-specific offsets and "
        "success/failure coefficients predict before each answer. Unseen skills fall back to pooled coefficients. "
        "Both models are fitted directly with each assumed guessing floor.",
        "",
        "Training, development and test learners are disjoint. Training item statistics are cross-fitted "
        "by learner. Development data choose skill shrinkage; test learners are reserved for evaluation. "
        "For held-out items or skills, their training rows and item statistics are excluded. The all-items "
        "condition may include naturally unseen items and skills. Skill hash selection was chosen after "
        "checking that the provided datasets yielded nonempty partitions.",
        "",
        "Brier and log loss are lower-is-better. The 95% paired interval is skill-shrunk minus pooled Brier, "
        "resampling held-out learners; intervals crossing zero do not establish a difference.",
        "",
    ]
    for title, data in sections:
        lines += [
            f"## {title}",
            "",
            "| Scenario | Assumed guess floor | Test events | Test learners | "
            "Pooled Brier | Skill-shrunk Brier | Paired difference, 95% interval |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for regime, result in data.items():
            for floor, row in result["floors"].items():
                lo, hi = row["paired_learner_bootstrap_95"]
                label = {
                    "warm_items": "all items",
                    "heldout_items": "held-out items",
                    "heldout_skills": "held-out skills",
                }[regime]
                lines.append(
                    f"| {label} | {floor} | {result['counts']['test_events']} | "
                    f"{result['counts']['test_learners']} | {row['arms']['pooled']['test']['brier']:.4f} | "
                    f"{row['arms']['skill_shrunk']['test']['brier']:.4f} | {lo:+.4f} to {hi:+.4f} |"
                )
        lines.append("")
    lines += [
        "## Interpretation and limitations",
        "",
        "- FORGET-SE ordering, skill identifiers, independent attempts and assistance semantics are not verified. "
        "Train-learner item statistics can include events later in calendar time than test events.",
        "- ASSISTments scores equal to one are compared with lower composite scores, not verified first-answer "
        "correctness. The deterministic 1-in-200 learner sample and exclusion of overlapping events are selective.",
        "- The source does not establish a clean held-out course; the other university tables do not establish "
        "reliable chronological binary response sequences. No real causal routing or mastery conclusion is claimed.",
        "- Synthetic learners are unvalidated toy worlds; their results do not establish real learning or transfer.",
        "- Guessing floors 0 and 0.25 are sensitivity assumptions, not observed item formats. Confidence intervals "
        "do not include training, model-selection, split or shared-item uncertainty.",
        "- The two JSON receipts include optimizer convergence, model parameters, log loss, calibration bins, "
        "per-history-length metrics, counts, and paired intervals.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "RESULTS.md").write_text(render())
