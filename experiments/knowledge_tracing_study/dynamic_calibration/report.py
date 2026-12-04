"""Write a compact report for the dynamic-calibration simulation."""

import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent
LABEL = {
    "lkt": "LKT throughout",
    "irt": "IRT throughout",
    "selected_hybrid": "Development-selected hybrid",
    "handoff_sensitivity": "LKT → IRT sensitivity",
}


def render():
    r = json.loads((ROOT / "results.json").read_text())
    d = r["design"]
    lines = [
        "# Independent student simulator: accumulating item calibration",
        "",
        "This is a controlled synthetic experiment, not verified evidence about real student learning. "
        "The student environment has no imports from any tested routing algorithm. It creates item demands, "
        "student responses, and changes in learner state independently of the routing arm.",
        "",
        f"The only real-data input is the FORGET-SE training score-one rate, "
        f"{r['real_training_summary']['score_one_rate']:.4f} from {r['real_training_summary']['training_events']} "
        "eligible events. It is used to parameterize the simulator, not to establish fidelity.",
        "",
        "## How data accumulate",
        "",
        "An independent background population answers randomly selected questions. After each milestone, "
        "an anchored 1PL calibration is refitted on all background responses available so far and a frozen "
        "item snapshot is published. Test learners never enter this calibration. Each test learner completes "
        "24 practice actions; every four actions the next snapshot becomes available. IRT replays prior "
        "answers against the current snapshot. Twelve separate fresh questions assess the resulting learner.",
        "",
        f"Background learners per snapshot: {', '.join(map(str, d['calibration_background_learners']))}. "
        f"Test: {len(d['test_seeds'])} seeds, {d['learners_per_seed_per_world']} learners per seed and world. "
        "The memorizer family is held out from both LKT training and handoff-rule selection.",
        "",
        "## Does item calibration improve?",
        "",
        "Centered item-difficulty RMSE compares the estimates with simulator-only hidden item demands; "
        "lower is better. These demands are not visible to the routing policies. Means are over three test seeds.",
        "",
        "| Background learners | Approx. responses per item | Rasch world RMSE | "
        "Nonlinear world RMSE | Memorizer world RMSE |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for n in d["calibration_background_learners"]:
        rows = [x for x in r["calibration_quality"] if x["background_learners"] == n]
        vals = [mean(x["relative_difficulty_rmse"] for x in rows if x["family"] == f) for f in d["families"]]
        exposure = mean(x["mean_item_exposures"] for x in rows)
        lines.append(f"| {n} | {exposure:.1f} | {vals[0]:.4f} | {vals[1]:.4f} | {vals[2]:.4f} |")
    lines += [
        "",
        "## Prediction as both learner and item evidence accumulate",
        "",
        "Each row below uses the same held-out questions for LKT and IRT. Brier score is lower-is-better. "
        "Later stages also have more learner answers, so these rows do not isolate the effect "
        "of item calibration alone.",
        "",
        "| World | Background learners | Test events | LKT Brier | IRT Brier |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for family in d["families"]:
        for i, n in enumerate(d["calibration_background_learners"]):
            rows = [entry["by_stage"][i] for entry in r["fixed_log_results"] if entry["family"] == family]
            n_events = sum(x["events"] for x in rows)
            lkt = mean(x["lkt_brier"] for x in rows)
            irt = mean(x["irt_brier"] for x in rows)
            lines.append(f"| {family} | {n} | {n_events} | {lkt:.4f} | {irt:.4f} |")
    lines += [
        "",
        "## Do the routing policies improve fresh assessment?",
        "",
        "All arms have the same initial simulated learners, bank, 24 practice opportunities and fresh probes. "
        "Worlds are summarized separately; the final average weights the three worlds equally.",
        "",
        "| World | Policy | Learners | Fresh accuracy | Expected fresh accuracy | Online Brier | Switched | "
        "Paired difference vs LKT, 95% interval |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in r["closed_loop_summary"]:
        lo, hi = row["paired_fresh_difference_vs_lkt_95"]
        lines.append(
            f"| {row['family']} | {LABEL[row['arm']]} | {row['learners']} | {row['fresh_accuracy']:.4f} | "
            f"{row['fresh_expected_accuracy']:.4f} | {row['online_brier']:.4f} | "
            f"{row['switched_fraction']:.1%} | {lo:+.4f} to {hi:+.4f} |"
        )
    selected = r["development"]["selected_rule"]
    forced = r["development"]["best_nonnull_sensitivity_rule"]
    lines += [
        "",
        f"Development-selected handoff rule: **{selected}** (`None` means do not switch). "
        f"The separate sensitivity arm uses the best non-null development rule **{forced}**, whose numbers "
        "mean minimum background exposures per item, minimum previously answered items meeting that exposure "
        "level, and maximum IRT variance. The sensitivity rule is exploratory.",
        "",
        "## Limited real-data fidelity check",
        "",
        f"Held-out FORGET-SE learners with at least six eligible events: "
        f"{r['fidelity_marginal']['real_test_learners_with_six_events']}; mean score for their first six events: "
        f"{r['fidelity_marginal']['real_mean_first_six_score']:.4f}. The synthetic background means below use "
        "the first six answers of each background learner; this single marginal check does not validate "
        "sequence, time, intervention or transfer behavior.",
        "",
        "| Synthetic world | Mean first-six score across seeds |",
        "| --- | ---: |",
    ]
    for family in d["families"]:
        x = [q["mean_first_six_score"] for q in r["fidelity_marginal"]["synthetic_background"] if q["family"] == family]
        lines.append(f"| {family} | {mean(x):.4f} |")
    lines += ["", "## Limits", ""]
    lines.extend("- " + x for x in r["limitations"])
    lines += [
        "",
        "The [machine-readable receipt](results.json) retains calibration snapshots, generated background "
        "events, fixed-log predictions, policy event traces and final simulated outcomes. The learner bootstrap "
        "intervals condition on the sampled generators and seeds; they are not real-world guarantees.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "RESULTS.md").write_text(render())
