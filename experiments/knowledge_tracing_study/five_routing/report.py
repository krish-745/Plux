"""Render the five-arm practice-routing comparisons."""

import json
from pathlib import Path

ROOT = Path(__file__).parent
LABEL = {"irt": "IRT", "pfa": "PFA", "lkt": "LKT", "pfa_to_irt": "PFA → IRT", "lkt_to_irt": "LKT → IRT"}


def render():
    data = json.loads((ROOT / "results.json").read_text())
    sensitivity = json.loads((ROOT / "results_handoff_sensitivity.json").read_text())
    real = data["real_fixed_log"]
    lines = [
        "# Five practice-routing arms",
        "",
        "A research comparison, not a production selection. IRT is a prototype-style Laplace belief and "
        "target-probability picker, not a reproduction of every decision in the full deployed engine. "
        "The recently implemented pooled PFA is used; LKT is the existing recency-count model.",
        "",
        "## Shared real-data question sequence",
        "",
        f"FORGET-SE: {real['test']['test_events']} responses from {real['test']['test_learners']} test learners. "
        "All arms predict the same observed question before the answer; this evaluates forecasts, not what "
        "would have happened had another question been selected. Source order and response semantics are unverified.",
        "",
        "| Arm | Brier ↓ | Log loss ↓ | IRT-selected events | Paired Brier difference vs IRT: 95% interval |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in real["test"]["arms"]:
        lo, hi = row["paired_brier_difference_vs_irt_95"]
        switch = row["irt_selected_events"] if row["irt_selected_events"] is not None else "—"
        lines.append(
            f"| {LABEL[row['arm']]} | {row['brier']:.4f} | {row['log_loss']:.4f} | {switch} | {lo:+.4f} to {hi:+.4f} |"
        )
    lines += [
        "",
        f"Development-selected real-data handoff rules: PFA {real['rules']['pfa']}; LKT {real['rules']['lkt']}. "
        "A rule requires the given number of prior provisionally eligible, item-seen observations "
        "and a maximum IRT variance. "
        "Item-seen status is only a calibration proxy; the thresholds are exploratory.",
        "",
        "## Closed-loop synthetic comparison",
        "",
        "Every arm starts from the same learner state and bank, selects the question closest to an "
        "illustrative 0.70 predicted success target, and gets 24 practice actions. "
        "Each has 1,440 paired learner-scenarios across four learner families, two memory models, two "
        "gain mechanisms, three seeds and 30 learners. Fresh assessments are separate six-question "
        "probes. The table weights all scenarios equally.",
        "",
        "In this first run, simulation development selected **never switch** for both handoff arms. "
        "Therefore their outcomes are exactly those of their respective starter arms; this is a finding "
        "of the selection procedure, not a test of what switching would achieve.",
        "",
        "| Arm | Fresh accuracy ↑ | Expected fresh accuracy ↑ | Online Brier ↓ | Learners switched | "
        "Paired fresh difference vs IRT: 95% interval |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in data["synthetic_closed_loop"]["summary"]:
        lo, hi = row["paired_fresh_difference_vs_irt_95"]
        lines.append(
            f"| {LABEL[row['arm']]} | {row['fresh_accuracy']:.4f} | {row['fresh_expected_accuracy']:.4f} | "
            f"{row['online_brier']:.4f} | {row['fraction_learners_switched']:.1%} | {lo:+.4f} to {hi:+.4f} |"
        )
    lines += [
        "",
        "## Sensitivity: handoff rule transferred from real development data",
        "",
        "This separately reruns the same worlds with the real-development rule transferred to both handoff "
        "arms. It is a sensitivity experiment, not a claim that the rule is calibrated to these worlds.",
        "",
        "| Arm | Fresh accuracy ↑ | Expected fresh accuracy ↑ | Online Brier ↓ | Learners switched | "
        "Paired fresh difference vs IRT: 95% interval |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in sensitivity["summary"]:
        lo, hi = row["paired_fresh_difference_vs_irt_95"]
        lines.append(
            f"| {LABEL[row['arm']]} | {row['fresh_accuracy']:.4f} | {row['fresh_expected_accuracy']:.4f} | "
            f"{row['online_brier']:.4f} | {row['fraction_learners_switched']:.1%} | {lo:+.4f} to {hi:+.4f} |"
        )
    lines += [
        "",
        "## Interpretation and remaining work",
        "",
        "- PFA and LKT predict observed answers slightly better in this split, but paired intervals "
        "are needed to judge the difference; a predictive win does not establish better learning.",
        "- Synthetic learners and gains are unvalidated. In fixed-gain worlds question difficulty cannot "
        "change learning; difficulty-sensitive worlds use an assumed gain mechanism.",
        "- The practice-only simulation contains no mastery or FSRS actions; they are excluded equally, "
        "not reproduced as a held-fixed full loop. Costs are matched action counts rather than measured minutes.",
        "- Intervals resample learner-scenarios conditional on these worlds and seeds; they do not quantify "
        "uncertainty about the generators, shared seeds, item calibration or development selection.",
        "- Per-world outcomes, configurations, event choices and denominators are in the JSON receipts. "
        "Thresholds, predictive selection, and example item-calibration proxies need independent validation.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "RESULTS.md").write_text(render())
