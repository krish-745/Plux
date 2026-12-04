"""Create an auditable report of all currently executed factorial screenings."""

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent


def read(name):
    return json.loads((ROOT / name).read_text())


def render():
    real = read("results_real_prediction_matrix.json")
    integrated = read("results_integrated_matrix.json")
    fidelity = read("results_fidelity_gate.json")
    structured_fidelity = read("results_structured_fidelity_gate.json")
    retention = read("results_retention_matrix.json")
    proof = read("results_proof_matrix.json")
    empirical = [read(f"results_empirical_matrix_{seed}.json") for seed in (101, 102, 103)]
    structured = [read(f"results_structured_matrix_{seed}.json") for seed in (201, 202, 203)]
    extended = read("results_extended_matrix.json")
    memory = read("results_assist_score_memory.json")
    cold = read("results_cold_start_matrix.json")
    summary = integrated["summaries"]
    factors = ("routing", "belief", "calibration", "proof", "review")
    lines = [
        "# Factorial experiment results",
        "",
        "**Exploratory screening only.** The empirical-bag generator failed the provisional observational "
        "fidelity gate; the separate closed-loop worlds have not established chronological or causal fidelity. "
        "These results must not be used to select a production winner.",
        "",
        "## Real learner forecast matrix",
        "",
        f"{len(real['results'])} combinations: three item initializations × two assumed guessing floors × "
        f"eight predictors. Each arm used {real['denominators']['test_learners']} held-out learners; "
        "the scores concern next-answer prediction on observed paths, with source ordering and help status unverified.",
        "",
        "| Calibration / assumed guess floor | Predictor | Responses | Brier | Log loss |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for row in real["results"]:
        lines.append(
            f"| {row['calibration_and_floor']} | {row['predictor']} | {row['n']} | "
            f"{row['brier']:.4f} | {row['log_loss']:.4f} |"
        )
    lines += [
        "",
        "### Held-out learner and item scenarios",
        "",
        "The held-out-item scenario uses distinct learner and item partitions. The source does not "
        "establish course identifiers, so a cold-course result is unavailable. "
        "Both scenarios inherit the ordering and assistance limitations above.",
        "",
        "| Predictor | Cold learner Brier | Held-out item Brier | Held-out item events |",
        "| --- | ---: | ---: | ---: |",
    ]
    learner_scores = cold["scenarios"]["cold_learner"]["evaluation"]["test"]["metrics"]
    item_scores = cold["scenarios"]["heldout_item"]["evaluation"]["test"]["metrics"]
    for name in sorted(learner_scores.keys() & item_scores.keys()):
        a, b = learner_scores[name]["all"], item_scores[name]["all"]
        lines.append(f"| {name} | {a['brier']:.4f} | {b['brier']:.4f} | {b['n']} |")
    lines += [
        "",
        "## Empirical synthetic fixed-log sensitivity",
        "",
        "The same 48 forecast combinations were run on three independently seeded draws "
        "from the real-training-fitted empirical bag generator. Item order is invented and "
        "the generator fails the provisional fidelity gate. These scores measure prediction "
        "of that generator’s responses, not real learning. The same matrix also ran on three draws "
        "from the structured empirical generator; both generators remain unvalidated for temporal or causal use.",
        "",
        "| Calibration / assumed guess floor | Predictor | Empirical bag Brier | Structured bag Brier |",
        "| --- | --- | ---: | ---: |",
    ]
    combined = defaultdict(list)
    for report in empirical:
        for row in report["results"]:
            combined[(row["calibration_and_floor"], row["predictor"])].append(row["brier"])
    structured_scores = defaultdict(list)
    for report in structured:
        for row in report["results"]:
            structured_scores[(row["calibration_and_floor"], row["predictor"])].append(row["brier"])
    for (calibration, predictor), values in sorted(combined.items()):
        lines.append(
            f"| {calibration} | {predictor} | {mean(values):.4f} | "
            f"{mean(structured_scores[(calibration, predictor)]):.4f} |"
        )
    lines += [
        "",
        "## Integrated synthetic screen",
        "",
        f"{len(summary)} combinations, each evaluated in {summary[0]['n']} scenarios "
        "(three seeds × four world families × two memory models). Each scenario has one synthetic learner "
        "with three skills; the 3,072 arm-scenario runs are paired, not 3,072 independent learners. "
        "Each arm receives 30 unit-cost action slots and the same nine sealed final probes.",
        "",
        "The axes are routing (fixed/target), belief (Elo/grid/PFA/LKT), item initialization "
        "(neutral/illustrative authored), proof (fixed/grid), and review (round-robin/ladder/Leitner/FSRS). "
        "This is the complete Cartesian product **of these implemented choices only**, not of every "
        "candidate in the plan. Fixed proof and review slots and equal unit costs are simplifications.",
        "",
        "| Factor | Choice | Mean fresh accuracy | Range across configurations | Mean first proofs / scenario |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for factor in factors:
        grouped = defaultdict(list)
        for row in summary:
            grouped[row["arm"][factor]].append(row)
        for name, rows in sorted(grouped.items()):
            accuracy = [r["fresh_accuracy"] for r in rows]
            proofs = mean(r["first_proofs"] / r["n"] for r in rows)
            lines.append(
                f"| {factor} | {name} | {mean(accuracy):.3f} | {min(accuracy):.3f}–{max(accuracy):.3f} | {proofs:.3f} |"
            )
    lines += [
        "",
        "These marginal numbers average correlated configurations and scenarios; they are descriptive, "
        "not independent estimates or evidence of statistical superiority. Full per-configuration "
        "and per-run records are in `results_integrated_matrix.json`. The per-arm paired bootstrap "
        "resamples only three seed clusters and cannot establish precision.",
        "",
        "## Review and proof stress tests",
        "",
        "The separate due-only review matrix uses equal **available** budget; actual spending can differ. "
        "Numbers below are expected success on fresh delayed toy probes, not learner outcomes.",
        "",
        "| Review policy | Mean expected fresh score | Mean time units spent |",
        "| --- | ---: | ---: |",
    ]
    for name in retention["policies"]:
        rows = [r for r in retention["runs"] if r["policy"] == name]
        lines.append(
            f"| {name} | {mean(r['fresh_expected_accuracy'] for r in rows):.4f} | "
            f"{mean(r['spent'] for r in rows):.2f} |"
        )
    lines += [
        "",
        "### Expanded integrated proof combinations",
        "",
        f"The extended screen includes {extended['counts']['arms']} combinations and "
        f"{extended['counts']['runs']} arm-scenario runs: 15 proof settings × seven beliefs × "
        "two routing modes × two item initializations × seven review policies. Each configuration shares "
        "24 paired scenarios, not independent real learners. Not every planned candidate is in this matrix.",
        "",
        "| Proof setting | Mean final fresh accuracy | Mean first proofs per scenario |",
        "| --- | ---: | ---: |",
    ]
    by_proof = defaultdict(list)
    for row in extended["summaries"]:
        by_proof[row["arm"]["proof"]].append(row)
    for name, rows in sorted(by_proof.items()):
        lines.append(
            f"| {name} | {mean(x['fresh_accuracy'] for x in rows):.4f} | "
            f"{mean(x['first_proofs'] / x['n'] for x in rows):.3f} |"
        )
    lines += [
        "",
        f"The separate proof matrix compares {len(next(iter(proof['by_world'].values())))} "
        "gate configurations across four synthetic worlds and three seeds. False-proof and "
        "nonmaster false-positive denominators are reported separately in `results_proof_matrix.json`. "
        "Some worlds lack mastered reference cases, so their coverage is undefined.",
        "",
        "## Real-data retention proxy",
        "",
        f"On a deterministic learner sample spanning {memory['source_counts']['source_rows']:,} source rows, "
        f"{memory['test_repeated_item_events']} held-out repeated-item events from "
        f"{memory['test_learners']} learners were scored. HLR Brier was "
        f"{memory['metrics']['hlr']['brier']:.4f} and time-logistic Brier was "
        f"{memory['metrics']['time_logistic']['brier']:.4f}. The target is whether the recorded "
        "score equals one, which mixes correctness and assistance; time-zone and selection issues "
        "remain. These numbers do not compare actual review schedules.",
        "",
        "## Fidelity and interpretation",
        "",
        f"The observational empirical-bag generator passed all four provisional distribution checks "
        f"on {sum(row['passes_all'] for row in fidelity['synthetic_vs_test'])} of "
        f"{len(fidelity['synthetic_vs_test'])} seeds. Thresholds were derived from train/development "
        "variation with explicit sensitivity floors; prior pilots had already examined the data. "
        "They are not expert-approved fidelity criteria, and the generator has no validated time, "
        "learning, intervention, or transfer process.",
        f"The structured empirical generator passed all four on "
        f"{sum(row['passes_all'] for row in structured_fidelity['synthetic_vs_test'])} of "
        f"{len(structured_fidelity['synthetic_vs_test'])} seeds; repeat-item behavior missed "
        "the provisional threshold on every seed.",
        "",
        "Real logs cannot reveal outcomes for questions or review times learners did not receive. "
        "Additional plan candidates, calibrated simulated learning dynamics, and confirmatory "
        "held-out integrated evaluations remain outstanding; see `COVERAGE.md`.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    text = render()
    (ROOT / "FACTORIAL_RESULTS.md").write_text(text)
    print(text)
