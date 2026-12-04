"""Build a transparent preliminary comparison from saved experiment receipts."""

import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent


def read(name):
    return json.loads((ROOT / name).read_text())


def render():
    real = read("results_forget_se_exploratory.json")
    synthetic = read("results_synthetic_smoke.json")
    calibration = read("results_calibration_exploratory.json")
    incumbent = read("results_incumbent_calibration.json")
    cold_prior = read("results_cold_item_prior.json")
    exam = read("results_exam_proxy.json")
    course = read("results_course_quiz_exploratory.json")
    routing = read("results_routing_smoke.json")
    gates = read("results_gate_smoke.json")
    selective = read("results_selective_smoke.json")
    fidelity = read("results_fidelity_pilot.json")
    review = read("results_review_smoke.json")
    historical = read("results_existing_loop_reproduction.json")
    head_to_head = read("results_existing_head_to_head.json")
    readiness = read("results_existing_readiness_reproduction.json")
    lines = [
        "# Preliminary knowledge-tracing experiments",
        "",
        "**Status: partial implementation and smoke runs; not a final benchmark or deployment recommendation.**",
        "",
        "Real-response replay assumes numeric source-order tokens are chronological; this is not verified. "
        "It excludes ambiguous ties, repeated items and fractional scores. Models are unevenly tuned and "
        "outcomes are not confirmed unassisted first answers. The synthetic worlds have not passed the fidelity gate.",
        "",
        "## Next-answer prediction",
        "",
        "Brier score (lower is better); separate real and synthetic experiments, not directly comparable.",
        "",
        "| Predictor | FORGET-SE | Toy synthetic |",
        "| --- | ---: | ---: |",
    ]
    names = sorted(set(real["metrics"]) | set(synthetic["metrics"]))
    for name in names:
        a = real["metrics"].get(name, {}).get("brier")
        b = synthetic["metrics"].get(name, {}).get("brier")
        lines.append(
            f"| {name} | {a:.4f} | {b:.4f} |"
            if a is not None and b is not None
            else f"| {name} | {a:.4f} | not run |"
            if a is not None
            else f"| {name} | not run | {b:.4f} |"
        )
    lines += [
        "",
        f"FORGET-SE: {real['test_learners']} held-out learners; "
        f"{next(iter(real['metrics'].values()))['n']} scored events. Source item ordering and assistance "
        "remain unverified; learner-bootstrap intervals are in the JSON receipt.",
        "",
        "## Item calibration",
        "",
        "| Method | Brier |",
        "| --- | ---: |",
    ]
    for name, metrics in calibration["metrics"].items():
        lines.append(f"| {name} | {metrics['brier']:.4f} |")
    lines.append(f"| prototype_batch_math | {incumbent['metrics']['prototype_batch']['brier']:.4f} |")
    lines.append(f"| fixed_3pl_map | {incumbent['metrics']['fixed_3pl_map']['brier']:.4f} |")
    lines += [
        "",
        "These are frozen priors fitted on training learners, evaluated with the same grid learner model. "
        "The Prototype 2 pure batch-calibration calculation uses experimental neutral seeds "
        "rather than a live snapshot. "
        "Zero held-out items are genuinely new, so this does not evaluate item cold start.",
        "",
        f"A separate held-out-item pilot used {cold_prior['test_items']} unseen items and "
        f"{cold_prior['test_learners']} held-out learners: neutral Brier "
        f"{cold_prior['metrics']['neutral']['brier']:.4f}, global prior "
        f"{cold_prior['metrics']['global']['brier']:.4f}, sequence prior "
        f"{cold_prior['metrics']['sequence']['brier']:.4f}. This is one split and sequence IDs "
        "are not verified content features.",
        "",
        f"An exam-proxy check excluded all {exam['denominators']['duplicate_exam_rows_excluded']} rows "
        f"with duplicate IDs, leaving {exam['denominators']['test_matched_learners']} held-out matched learners. "
        f"Quiz-rate Brier was {exam['metrics']['quiz_rate_brier']:.4f} versus "
        f"{exam['metrics']['training_kc_rate_brier']:.4f} for a training exam-rate baseline. "
        "KC mapping, exam timing and assessment independence are unverified.",
        "",
        f"A static university quiz pilot has {course['test_rows']} held-out quiz rows. "
        f"Neutral and shrunk item-rate Brier were {course['metrics']['neutral']['brier']:.4f} and "
        f"{course['metrics']['shrunk_item']['brier']:.4f}, respectively. These apply only to "
        "full-or-zero scores; excluding partial scores conditions on outcomes and biases the sample. "
        "Student identity linkage across quizzes is unverified.",
        "",
        "## Proof-gate toy stress test",
        "",
        "| Gate | First proofs | False among proofs | True coverage |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, value in gates["results"].items():
        false = "undefined" if value["false_proof_fraction"] is None else f"{value['false_proof_fraction']:.1%}"
        coverage = "undefined" if value["coverage"] is None else f"{value['coverage']:.1%}"
        lines.append(f"| {name} | {value['proofs']} | {false} | {coverage} |")
    lines += [
        "",
        "Here mastery is a synthetic reference-item success probability of at least 0.60. "
        "This arbitrary smoke-test cutoff is not the plan’s validated mastery criterion. "
        "No gate meets a proven real-world 5% safety guarantee.",
        f"A development-calibrated selective test used {selective['calibration_learners']} synthetic calibration "
        f"learners and {selective['test_learners']} held-out synthetic learners; its chosen threshold was "
        f"{selective['selected_threshold']}, and it awarded {selective['test_proofs']} proofs. "
        "A null threshold is honest abstention, not evidence of safety or high coverage.",
        "",
        "## Reproduced historical full-loop simulation",
        "",
        "384 cases; results exactly reproduce the existing saved benchmark. Study minutes differ across arms, "
        "so assessment scores are not an equal-time comparison.",
        "",
        "| Opening | Final correct / assigned | Delayed correct / assigned | Minutes / case | "
        "Genuine / false first proofs |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for name, row in historical["arms"].items():
        final = row["assessment"]["final"]["correct_per_assigned"]
        delayed = row["assessment"]["delayed"]["correct_per_assigned"]
        minutes = row["effort"]["study_minutes_per_case"]
        proofs = row["proofs"]
        lines.append(
            f"| {name} | {final:.2%} | {delayed:.2%} | {minutes:.1f} | {proofs['genuine']} / {proofs['false']} |"
        )
    lines += [
        "",
        "Separate four-engine historical head-to-head, also exactly reproduced:",
        "",
        "| Engine | Final correct / assigned | Delayed correct / assigned | Minutes / case | "
        "Genuine / false first proofs |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for name, row in head_to_head["arms"].items():
        final = row["assessment"]["final"]["correct_per_assigned"]
        delayed = row["assessment"]["delayed"]["correct_per_assigned"]
        minutes = row["effort"]["study_minutes_per_case"]
        proofs = row["proofs"]
        lines.append(
            f"| {name} | {final:.2%} | {delayed:.2%} | {minutes:.1f} | {proofs['genuine']} / {proofs['false']} |"
        )
    lines += [
        "",
        "Historical staged calibration and handoff, exactly reproduced:",
        "",
        "| Policy | Final correct / assigned | Delayed correct / assigned | Minutes / case | "
        "Genuine / false first proofs |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for name, row in readiness["arms"].items():
        final = row["assessment"]["final"]["correct_per_assigned"]
        delayed = row["assessment"]["delayed"]["correct_per_assigned"]
        minutes = row["effort"]["study_minutes_per_case"]
        proofs = row["proofs"]
        lines.append(
            f"| {name} | {final:.2%} | {delayed:.2%} | {minutes:.1f} | {proofs['genuine']} / {proofs['false']} |"
        )
    lines += [
        "",
        "These are historical synthetic learners and do not establish real learning or policy effects.",
        "",
        "## Routing and fidelity",
        "",
        "In the toy matched-opportunity routing smoke test, fresh assessment accuracy was:",
    ]
    for name, value in routing["mean_assessment_accuracy"].items():
        lines.append(f"- {name}: {value:.1%}")
    lines += [
        "",
        "Toy review smoke test, fresh assessment accuracy averaged across 24 world/seed "
        "scenarios per policy (forced equal review slots; no validated fidelity):",
        "",
        "| Review policy | Accuracy |",
        "| --- | ---: |",
    ]
    for policy in review["policies"]:
        value = mean(row["fresh_accuracy"] for row in review["runs"] if row["policy"] == policy)
        lines.append(f"| {policy} | {value:.1%} |")
    comparison = fidelity["comparisons_to_test"]
    lines += [
        "",
        "The synthetic versus held-out real score-category total-variation distance was "
        f"{comparison['synthetic']['score_category_total_variation']:.3f}, compared with "
        f"{comparison['train']['score_category_total_variation']:.3f} for training versus held-out real. "
        "These descriptive distances do not establish fidelity.",
        "",
        "ASSISTments prefix results are excluded from the ranking because filtering on final attempt "
        "and hint counts conditions on post-answer behavior. The full fidelity suite, "
        "full source coverage, remaining algorithm families, and all-module held-out "
        "comparisons are outstanding. See README and JSON receipts for reproducible commands and limits.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    report = render()
    (ROOT / "PRELIMINARY_RESULTS.md").write_text(report)
    print(report)
