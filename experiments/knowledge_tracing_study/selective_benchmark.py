"""Development-fit abstention on disjoint toy learners, never a real safety claim."""

import argparse
import json
import random
from pathlib import Path

from .predictors import GridIRT
from .selective import fit_threshold
from .worlds import Action, Item, World


def sample(seed, count, steps):
    rng = random.Random(seed)
    rows = []
    for learner in range(count):
        family = ("continuous", "competency", "memorizer", "no_learning")[learner % 4]
        world = World(family, seed, str(learner), {"s": rng.random()}, forgetting_rate=0)
        ref = Item("ref", "s", "ref", 0.5)
        _, truth = world.probe(Action(ref, 0, "ref", practice=False))
        true_mastery = truth.success_probability >= 0.6
        model, families, last = GridIRT(), set(), False
        for step in range(steps):
            fam = "a" if step % 2 else "b"
            item = Item(f"q{step}", "s", fam, 0.5)
            event, _ = world.step(Action(item, 0, f"check-{step}", practice=False))
            last = event.first_correct
            if last:
                families.add(fam)
            model.observe(int(last), 0.0, 0.25)
        # Gate scores are computable only when the common evidence bar is met.
        score = float(model.mass[model.points >= 1.0].sum()) if len(families) >= 2 and last else -1.0
        rows.append((score, int(not true_mastery)))
    return rows


def run(seed=35, calibration_learners=2000, test_learners=2000, steps=12):
    if min(calibration_learners, test_learners, steps) < 1:
        raise ValueError("counts must be positive")
    calibration = sample(seed, calibration_learners, steps)
    test = sample(seed + 10000, test_learners, steps)
    # Fixed before calibration. The risk target is the plan's empirical target,
    # not a guarantee under model or population shifts.
    candidates = tuple(i / 100 for i in range(70, 100))
    selected = fit_threshold(calibration, candidates, max_risk=0.05, alpha=0.05)
    awards = [error for score, error in test if selected.accepts(score)]
    mastered = sum(1 - error for _, error in test)
    genuine = sum(1 - error for error in awards)
    return {
        "seed": seed,
        "calibration_learners": calibration_learners,
        "test_learners": test_learners,
        "selected_threshold": selected.score,
        "calibration_selected": selected.selected,
        "calibration_risk_bound": selected.upper_bound,
        "test_proofs": len(awards),
        "test_false_proofs": sum(awards),
        "test_genuine_proofs": genuine,
        "test_true_mastered": mastered,
        "test_false_proof_fraction": sum(awards) / len(awards) if awards else None,
        "test_coverage": genuine / mastered if mastered else None,
        "limitations": [
            "uncalibrated toy worlds; no real-world proof risk guarantee",
            "score is a fixed-check posterior; no adaptive stopping is evaluated",
            "threshold candidates were specified after earlier pilot results",
            "scenario reference probability cutoff is illustrative and not expert-defined",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed", type=int, default=35)
    parser.add_argument("--learners", type=int, default=2000)
    args = parser.parse_args()
    result = run(args.seed, args.learners, args.learners)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
