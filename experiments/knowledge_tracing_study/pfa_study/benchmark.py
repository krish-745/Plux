"""Fit and evaluate PFA on learner-held-out real and synthetic sequences."""

import argparse
import hashlib
import json
import math
import random
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import numpy as np

from .. import worlds
from ..forget_se import Event, load
from ..replay import sequences, split
from .model import design, fit, predict_array

PENALTIES = (0.001, 0.01, 0.1)
FLOORS = (0.0, 0.25)


def stable_bucket(value, namespace, count):
    return int.from_bytes(hashlib.sha256(f"{namespace}:{value}".encode()).digest()[:8], "big") % count


def is_heldout_item(item):
    return stable_bucket(item, "pfa-study-items-v1", 5) == 0


def is_heldout_skill(skill):
    return stable_bucket(skill, "pfa-skills-1", 5) == 0


def counts_for_item(histories, cold=False, excluding_fold=None, skill_cold=False):
    result = defaultdict(lambda: [0, 0])
    for (learner, skill), sequence in histories.items():
        if (
            split(learner) != "train"
            or (excluding_fold is not None and stable_bucket(learner, "pfa-fold", 5) == excluding_fold)
            or (skill_cold and is_heldout_skill(skill))
        ):
            continue
        for event in sequence:
            if cold and is_heldout_item(event.item):
                continue
            result[event.item][0] += event.binary_outcome
            result[event.item][1] += 1
    return result


def difficulty(counts, item):
    wins, n = counts.get(item, (0, 0))
    p = (wins + 10) / (n + 20)
    return -math.log(p / (1 - p))


def rows_for(histories, partition, cold=False, skill_cold=False):
    """Pre-answer outcomes only; training item statistics cross-fit by learner."""
    global_counts = counts_for_item(histories, cold, skill_cold=skill_cold)
    folds = [counts_for_item(histories, cold, i, skill_cold) for i in range(5)] if partition == "train" else None
    rows = []
    for (learner, skill), sequence in sorted(histories.items()):
        if split(learner) != partition or (partition == "train" and skill_cold and is_heldout_skill(skill)):
            continue
        wins = losses = 0
        item_counts = folds[stable_bucket(learner, "pfa-fold", 5)] if folds is not None else global_counts
        for event in sequence:
            heldout = is_heldout_item(event.item)
            # The held-out item cannot affect any training model feature or target.
            if partition == "train" and cold and heldout:
                continue
            rows.append(
                {
                    "learner": learner,
                    "skill": skill,
                    "item": event.item,
                    "successes": wins,
                    "failures": losses,
                    "difficulty": difficulty(item_counts, event.item),
                    "outcome": event.binary_outcome,
                    "heldout_item": heldout,
                    "item_seen_in_training": event.item in global_counts,
                }
            )
            wins += event.binary_outcome
            losses += 1 - event.binary_outcome
    return rows


def probabilities(model, rows):
    index = {skill: i for i, skill in enumerate(model.skills)}
    return predict_array(design(rows, index, model.specific), np.array(model.coefficients), model.guess)


def metrics(p, y):
    if len(y) == 0:
        return {"n": 0, "brier": None, "log_loss": None, "observed": None, "predicted": None}
    p, y = np.asarray(p), np.asarray(y)
    clip = np.clip(p, 1e-12, 1 - 1e-12)
    return {
        "n": len(y),
        "brier": float(np.mean((p - y) ** 2)),
        "log_loss": float(np.mean(-y * np.log(clip) - (1 - y) * np.log1p(-clip))),
        "observed": float(np.mean(y)),
        "predicted": float(np.mean(p)),
    }


def evaluate(histories, *, bootstrap=500):
    if bootstrap < 2:
        raise ValueError("at least two bootstrap replicates required")
    output = {}
    for regime in ("warm_items", "heldout_items", "heldout_skills"):
        cold = regime == "heldout_items"
        skill_cold = regime == "heldout_skills"
        train = rows_for(histories, "train", cold, skill_cold)
        development = rows_for(histories, "development", cold, skill_cold)
        test = rows_for(histories, "test", cold, skill_cold)
        if cold:
            development = [r for r in development if r["heldout_item"]]
            test = [r for r in test if r["heldout_item"]]
        if skill_cold:
            development = [r for r in development if is_heldout_skill(r["skill"])]
            test = [r for r in test if is_heldout_skill(r["skill"])]
        if not train or not development or not test:
            raise ValueError(f"{regime} needs nonempty train, development and test rows")
        data = {
            "counts": {
                "train_events": len(train),
                "development_events": len(development),
                "test_events": len(test),
                "train_learners": len({r["learner"] for r in train}),
                "development_learners": len({r["learner"] for r in development}),
                "test_learners": len({r["learner"] for r in test}),
                "unseen_test_skills": len({r["skill"] for r in test} - {r["skill"] for r in train}),
                "unseen_test_item_events": sum(not r["item_seen_in_training"] for r in test),
            },
            "floors": {},
        }
        for floor in FLOORS:
            arms, forecasts = {}, {}
            for name, specific in (("pooled", False), ("skill_shrunk", True)):
                candidates = []
                for strength in PENALTIES:
                    model = fit(
                        train,
                        specific=specific,
                        guess=floor,
                        penalty=0.01,
                        skill_penalty=strength,
                        max_iter=1200,
                        tolerance=1e-5,
                    )
                    if not model.converged:
                        raise RuntimeError(
                            f"PFA fit did not converge: {regime}, {name}, floor={floor}, penalty={strength}"
                        )
                    development_metrics = metrics(
                        probabilities(model, development), [r["outcome"] for r in development]
                    )
                    candidates.append((development_metrics["brier"], strength, model, development_metrics))
                    if not specific:  # Skill penalty has no effect on pooled models.
                        break
                _, strength, model, dev_metrics = min(candidates, key=lambda x: (x[0], x[1]))
                prediction = probabilities(model, test)
                forecasts[name] = prediction
                y = np.array([r["outcome"] for r in test])
                calibration = []
                for i in range(10):
                    mask = (prediction >= i / 10) & ((prediction < (i + 1) / 10) if i < 9 else (prediction <= 1))
                    calibration.append({"bin": [i / 10, (i + 1) / 10], **metrics(prediction[mask], y[mask])})
                horizon = {}
                for count in sorted({r["successes"] + r["failures"] for r in test}):
                    mask = np.array([r["successes"] + r["failures"] == count for r in test])
                    horizon[str(count)] = metrics(prediction[mask], y[mask])
                arms[name] = {
                    "test": metrics(prediction, y),
                    "development": dev_metrics,
                    "calibration": calibration,
                    "by_prior_answers": horizon,
                    "skill_penalty": strength,
                    "development_candidates": [{"skill_penalty": s, "brier": v} for v, s, _, _ in candidates],
                    "coefficients": list(model.coefficients),
                    "skills": list(model.skills),
                    "optimizer": {
                        "iterations": model.iterations,
                        "converged": model.converged,
                        "gradient_norm": model.gradient_norm,
                    },
                }
            clusters = defaultdict(list)
            differences = (forecasts["skill_shrunk"] - y) ** 2 - (forecasts["pooled"] - y) ** 2
            for i, row in enumerate(test):
                clusters[row["learner"]].append(float(differences[i]))
            rng = random.Random(81721)
            learners = sorted(clusters)
            draws = []
            for _ in range(bootstrap):
                sample = rng.choices(learners, k=len(learners))
                values = [x for learner in sample for x in clusters[learner]]
                draws.append(sum(values) / len(values))
            draws.sort()
            data["floors"][str(floor)] = {
                "arms": arms,
                "skill_minus_pooled_brier": float(np.mean(differences)),
                "paired_learner_bootstrap_95": [
                    draws[int(0.025 * (bootstrap - 1))],
                    draws[int(0.975 * (bootstrap - 1))],
                ],
            }
        output[regime] = data
    return output


def synthetic(seed, learners=240, steps=18):
    """Uncalibrated fixed-action generator; the model sees only generated responses."""
    histories = {}
    for learner in range(learners):
        identifier = f"synthetic-{seed}-{learner}"
        rng = random.Random(seed * 1000 + learner)
        names = ("skill-a", "skill-b", "skill-c")
        family = ("continuous", "competency", "memorizer", "no_learning")[learner % 4]
        memory = ("power", "mixture")[(learner // 4) % 2]
        world = worlds.World(family, seed, identifier, {s: rng.random() for s in names}, memory=memory)
        for i in range(steps):
            skill = names[i % 3]
            item = worlds.Item(f"item-{skill}-{i // 3}", skill, f"family-{i % 2}", (0.2, 0.5, 0.8)[(i // 3) % 3])
            obs, _ = world.step(worlds.Action(item, i, f"practice-{i}"))
            histories.setdefault((identifier, skill), []).append(
                Event(i, identifier, item.id, skill, i, Decimal(int(obs.first_correct)))
            )
    return histories


def run(path, seeds=(7401, 7402, 7403), bootstrap=500):
    path = Path(path)
    real, exclusions = sequences(load(path))
    real_result = evaluate(real, bootstrap=bootstrap)
    synthetic_results = {str(seed): evaluate(synthetic(seed), bootstrap=bootstrap) for seed in seeds}
    return {
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "excluded_real_events": exclusions,
        "protocol": {
            "learners": "SHA-256 learner partitions train/development/test",
            "item_training": "five-fold learner cross-fitted Beta(10,10) item score; training partition only",
            "heldout_items": "hash 20% of items, exclude entirely from training targets and history",
            "heldout_skills": "hash skills and exclude held-out skills from training and item statistics",
            "selection": "development Brier chooses skill shrinkage; pooled regularization fixed",
            "guessing": "0 and 0.25 predeclared assumptions; format and actual guessing unknown",
            "predict_then_update": True,
            "bootstrap": bootstrap,
            "bootstrap_unit": "learner",
        },
        "real": real_result,
        "synthetic": synthetic_results,
        "limitations": [
            "FORGET-SE source ordering, skill tokens, first-answer status and help semantics unverified.",
            "Cross-learner chronology unknown; item model may use observations later in real time.",
            "Synthetic worlds are not validated for causal learning or target-domain fidelity.",
            "One real split, test-selected prior results and exploratory hyperparameters are not confirmatory.",
            "The held-out skill hash namespace was chosen after checking that these datasets have nonempty partitions.",
            "No held-out course field, real practice routing or real mastery labels are available.",
            "A guessed floor cannot be inferred from these source records; both values are sensitivity analyses.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--bootstrap", type=int, default=500)
    args = parser.parse_args()
    Path(args.output).write_text(
        json.dumps(run(args.forget_se, bootstrap=args.bootstrap), indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
