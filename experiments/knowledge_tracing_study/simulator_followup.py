"""Held-out observational fidelity study for training-fitted learner generators.

FORGET-SE records are unordered observations, not known mastery or learning
trajectories. Selection uses development learners only. Test results are
exploratory because this dataset and earlier test results have been inspected.
"""

import argparse
import hashlib
import json
from pathlib import Path

from . import empirical_world, fidelity, forget_se, structured_empirical


def partitions(events):
    groups = {name: [] for name in ("train", "development", "test")}
    for event in events:
        groups[empirical_world.split(event.learner)].append(event)
    if any(not rows for rows in groups.values()):
        raise ValueError("nonempty train, development and test learner partitions required")
    return groups


def metrics(reference, generated):
    """Compare distributions and joint structure, including missing coverage.

    Co-occurrence is weighted by its occurrence in the reference; this avoids
    diluting errors across the many rare pairs in a large item universe.
    """
    if not reference or not generated:
        raise ValueError("nonempty reference and generated observations required")
    comparison = fidelity.compare(fidelity.summarize(reference), fidelity.summarize(generated))
    nr, pr, jr = structured_empirical._joint_counts(reference)
    ng, pg, jg = structured_empirical._joint_counts(generated)

    def weighted_error(a, b):
        total = sum(a.values())
        return sum(v * abs(v / nr - b[k] / ng) for k, v in a.items()) / total if total else None

    def coverage(a, b):
        total = sum(a.values())
        return sum(v for k, v in a.items() if k in b) / total if total else None

    # Only reference cells determine weighting; unsupported cells are errors, not
    # silently dropped. Extra generated cells are captured by total variation.
    def prevalence_tv(a, b):
        sa, sb = sum(a.values()), sum(b.values())
        return sum(abs(a[k] / sa - b[k] / sb) for k in a.keys() | b.keys()) / 2 if sa and sb else None

    conditional = empirical_world.diagnostics(reference, generated)
    return {
        "conditional_score_mae": conditional["conditional_score_mean_absolute_error"],
        "conditional_reference_coverage": conditional["conditional_reference_events_covered"] / len(reference),
        "score_category_tv": comparison["score_category_total_variation"],
        "score_wasserstein": comparison["score_wasserstein"],
        "learner_wasserstein": comparison["learner_wasserstein"],
        "pair_prevalence_weighted_mae": weighted_error(pr, pg),
        "cooccurrence_prevalence_weighted_mae": weighted_error(jr, jg),
        "pair_occurrence_coverage": coverage(pr, pg),
        "cooccurrence_occurrence_coverage": coverage(jr, jg),
        "pair_occurrence_tv": prevalence_tv(pr, pg),
        "cooccurrence_occurrence_tv": prevalence_tv(jr, jg),
        "reference_learners": nr,
        "generated_learners": ng,
    }


def selection_score(result):
    """Equal-weight bounded observational distances; no acceptance threshold."""
    components = [
        result["score_category_tv"],
        result["pair_occurrence_tv"],
        result["cooccurrence_occurrence_tv"],
        result["conditional_score_mae"],
        1 - result["conditional_reference_coverage"],
        result["learner_wasserstein"]["repeated_item_fraction"]["distance"],
        result["learner_wasserstein"]["binary_success_rate_per_learner"]["distance"],
    ]
    # Undefined metrics must never turn into an apparently good score.
    return sum(components) / len(components) if all(x is not None for x in components) else None


def evaluate(events, seeds=(11, 12, 13)):
    if len(seeds) < 3 or len(set(seeds)) != len(seeds):
        raise ValueError("at least three distinct seeds required")
    groups = partitions(events)
    models = {
        "independent": empirical_world.EmpiricalWorld(groups["train"]),
        "structured": structured_empirical.StructuredEmpirical(groups["train"]),
    }
    counts = {name: {"learners": len({e.learner for e in rows}), "events": len(rows)} for name, rows in groups.items()}
    dev = {}
    for name, model in models.items():
        runs = []
        for seed in seeds:
            generated = model.generate(counts["development"]["learners"], seed)
            measured = metrics(groups["development"], generated)
            runs.append({"seed": seed, "metrics": measured, "selection_score": selection_score(measured)})
        scores = [run["selection_score"] for run in runs]
        dev[name] = {
            "runs": runs,
            "mean_selection_score": sum(scores) / len(scores) if all(s is not None for s in scores) else None,
        }
    eligible = [(v["mean_selection_score"], k) for k, v in dev.items() if v["mean_selection_score"] is not None]
    if not eligible:
        raise ValueError("development metrics unavailable; cannot select a generator")
    selected = min(eligible)[1]
    test = []
    for seed in seeds:
        generated = models[selected].generate(counts["test"]["learners"], seed + 100000)
        test.append({"seed": seed + 100000, "metrics": metrics(groups["test"], generated)})
    return {
        "status": "exploratory observational comparison; simulator fidelity not validated",
        "split": "SHA-256 learner partition, 60/20/20 nominal; model fit train, selection development, assessment test",
        "counts": counts,
        "selection": (
            "lowest mean development score across seeds; equal weight score "
            "TV, pair TV, cooccurrence TV, conditional score MAE, uncovered "
            "conditional fraction, repeat fraction W1, binary learner success "
            "W1; ties by name"
        ),
        "development": dev,
        "selected_generator": selected,
        "test": test,
        "real_train_vs_development": metrics(groups["development"], groups["train"]),
        "real_train_vs_test": metrics(groups["test"], groups["train"]),
        "limitations": [
            "No hidden mastery labels enter fitting, selection or evaluation; observed scores are not mastery truth.",
            (
                "Scores, time order, assistance and item semantics are unverified;"
                " bags do not identify learning, forgetting or intervention "
                "effects."
            ),
            (
                "The data and test split were previously inspected; this is not "
                "prospective validation or a causal policy evaluation."
            ),
            (
                "Metrics and selection weights are exploratory, with no validated "
                "acceptance thresholds or uncertainty intervals."
            ),
            "Fitted aggregates and generated records are not guaranteed private; report contains aggregates only.",
        ],
    }


def run(path, seeds=(11, 12, 13)):
    report = evaluate(forget_se.load(path), seeds)
    report["input_sha256"] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = json.dumps(run(args.forget_se), indent=2, allow_nan=False) + "\n"
    Path(args.output).write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
