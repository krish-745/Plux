"""Render the observed-log FSRS and fixed-ladder comparison."""

import json
from pathlib import Path

ROOT = Path(__file__).parent


def render():
    data = json.loads((ROOT / "results.json").read_text())
    result = data["evaluation"]
    lines = [
        "# FSRS versus fixed ladder: observed real-data replay",
        "",
        "This comparison uses the same recorded repeated-item events for both schedulers. "
        "It compares forecasts and hypothetical due dates, not the effects of applying the schedules.",
        "",
        f"The deterministic 1-in-{data['modulus']} learner sample scanned {data['source_counts']['source_rows']:,} "
        f"source rows. Calibration used {result['development_events']} repeated events from "
        f"{result['development_learners']} development learners; evaluation used {result['test_events']} "
        f"events from {result['test_learners']} separate test learners.",
        "",
        "A two-parameter logistic mapping converts each rule's state to the probability of a score of one. "
        "Each mapping is fitted on the same development events and assessed on the same held-out events. "
        "The baseline is stock Prototype 2 FSRS-6 at 0.9 target retention; the comparator is an illustrative "
        "1, 3, 7, 14, 30-day ladder that moves one rung up/down.",
        "",
        "| Metric | FSRS | Fixed ladder |",
        "| --- | ---: | ---: |",
    ]
    fsrs, ladder = result["methods"]["fsrs"], result["methods"]["ladder"]
    lines += [
        f"| Brier score (lower is better) | {fsrs['test']['brier']:.4f} | {ladder['test']['brier']:.4f} |",
        f"| Log loss (lower is better) | {fsrs['test']['log_loss']:.4f} | {ladder['test']['log_loss']:.4f} |",
        f"| Events classified as due | {fsrs['due_fraction']:.1%} | {ladder['due_fraction']:.1%} |",
        f"| Mean previously scheduled interval (days) | {fsrs['mean_scheduled_days']:.2f} | "
        f"{ladder['mean_scheduled_days']:.2f} |",
        "",
    ]
    lo, hi = result["paired_learner_bootstrap_95"]
    lines += [
        f"FSRS minus ladder Brier: {result['fsrs_minus_ladder_brier']:+.4f}, "
        f"paired learner-bootstrap 95% interval [{lo:+.4f}, {hi:+.4f}]. "
        f"The two rules disagree on due status for {result['due_disagreement_fraction']:.1%} of test events.",
        "",
        "Important limits:",
        "",
    ]
    lines.extend("- " + limit for limit in data["limitations"])
    lines += [
        "",
        "The average suggested interval among observed repeat events is not the number of reviews "
        "a learner would receive under either policy. Log data do not establish which scheduler causes "
        "higher retention or lower burden; a matched, randomized policy comparison is needed for that decision.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "RESULTS.md").write_text(render())
