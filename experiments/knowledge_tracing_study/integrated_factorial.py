"""Integrated factorial screening in uncalibrated toy worlds, not a learning claim.

All arms use the same fixed schedule and unit-cost slots. Proof responses are
assessment only; practice and review receive feedback. Sealed probes are never
available to selectors or updates. The difficulty labels are illustrative priors,
not calibrated estimates. Run with ``python -m experiments.knowledge_tracing_study.integrated_factorial``.
"""

import argparse
import itertools
import json
import random
from dataclasses import asdict, dataclass
from functools import lru_cache
from statistics import mean

from . import gates, predictors, worlds
from .review_benchmark import Scheduler
from .routing_benchmark import fit_development

ROUTING = ("fixed", "target")
BELIEF = ("elo", "grid", "pfa", "lkt")
CALIBRATION = ("neutral", "authored")
PROOF = ("fixed", "grid")
REVIEW = ("round_robin", "ladder", "leitner", "fsrs")
SKILLS = ("s0", "s1", "s2")
VERSION = "toy-bank-v1"


@lru_cache(maxsize=128)
def development_coefficients(seed):
    """Fit count models on separate toy learner IDs and a separate item bank."""
    return fit_development(seed)


@dataclass(frozen=True)
class Arm:
    routing: str
    belief: str
    calibration: str
    proof: str
    review: str

    def __post_init__(self):
        for value, choices in zip(asdict(self).values(), (ROUTING, BELIEF, CALIBRATION, PROOF, REVIEW), strict=True):
            if value not in choices:
                raise ValueError(f"unknown component: {value}")


def arms():
    return tuple(Arm(*values) for values in itertools.product(ROUTING, BELIEF, CALIBRATION, PROOF, REVIEW))


@dataclass(frozen=True)
class Candidate:
    """Public metadata only; world difficulty is deliberately absent."""

    id: str
    skill: str
    family: str
    authored: float


def bank(slots):
    """Disjoint operational/probe IDs; world parameters stay on evaluator side."""
    public, hidden, probes = [], {}, []
    for skill in SKILLS:
        for kind, count in (("practice", slots), ("proof", slots)):
            for i in range(count):
                item_id = f"{kind}-{skill}-{i:03d}"
                family = f"f{i % 2}"
                label = (-1.0, 0.0, 1.0)[i % 3]
                public.append(Candidate(item_id, skill, family, label))
                # This independent fixed demand is never supplied to policy code.
                hidden[item_id] = worlds.Item(item_id, skill, family, (0.7, 0.3, 0.5)[i % 3])
        for i in range(3):
            probes.append(worlds.Item(f"sealed-{skill}-{i}", skill, f"sealed-family-{i % 2}", 0.5))
    assert not set(hidden).intersection(item.id for item in probes)
    return tuple(public), hidden, tuple(probes)


def choose_item(candidates, model, routing, calibration):
    """Choose only from public metadata and observable-history belief."""
    if not candidates:
        raise ValueError("empty operational bank")

    def difficulty(item):
        return item.authored if calibration == "authored" else 0.0

    if routing == "fixed":
        return min(candidates, key=lambda item: item.id)
    return min(candidates, key=lambda item: (abs(model.predict(difficulty(item), 0.0) - 0.7), item.id))


def make_gate(name):
    if name == "fixed":
        return gates.FixedRule(VERSION, ("f0", "f1"), 2, 3)
    return gates.GridIRT(VERSION, ("f0", "f1"), (-2, -1, 0, 1, 2), (1, 1, 1, 1, 1), 0, 0.7)


def run_arm(arm, seed, family="continuous", memory="power", slots=30, delay=14):
    if type(seed) is not int or type(slots) is not int or slots < 3 or type(delay) is not int or delay < 1:
        raise ValueError("seed, slots >= 3 and delay >= 1 must be integers")
    public, hidden, probes = bank(slots)
    world = worlds.World(family, seed, "learner", dict(zip(SKILLS, (0.3, 0.5, 0.7), strict=True)), memory=memory)
    pfa, lkt = development_coefficients(seed) if arm.belief in ("pfa", "lkt") else (None, None)
    factories = {
        "elo": predictors.Elo,
        "grid": predictors.GridIRT,
        "pfa": lambda: predictors.Counts(pfa),
        "lkt": lambda: predictors.Counts(lkt, True),
    }
    models = {s: factories[arm.belief]() for s in SKILLS}
    proof = {s: make_gate(arm.proof) for s in SKILLS}
    scheduler = Scheduler(arm.review, SKILLS)
    used, proven, trace, first_proofs = set(), set(), [], []
    for slot in range(slots):
        now = float(slot)
        kind = ("practice", "proof", "review")[slot % 3]
        # Proof decisions affect future scheduling; after all skills pass, keep
        # spending the fixed budget rather than terminate early.
        if kind == "review":
            eligible = proven or set(SKILLS)
            skill = scheduler.choose(eligible)
            pool_kind = "practice"
        else:
            eligible = set(SKILLS) - proven or set(SKILLS)
            skill = min(eligible, key=lambda s: (sum(t["skill"] == s and t["kind"] == kind for t in trace), s))
            pool_kind = kind
        pool = [c for c in public if c.skill == skill and c.id.startswith(pool_kind + "-") and c.id not in used]
        item = choose_item(pool, models[skill], arm.routing, arm.calibration)
        used.add(item.id)
        b = item.authored if arm.calibration == "authored" else 0.0
        prediction = models[skill].predict(b, 0.0)
        obs, truth = world.step(
            worlds.Action(hidden[item.id], now, f"slot-{slot}", feedback=kind != "proof", practice=kind != "proof")
        )
        if isinstance(models[skill], predictors.Counts):
            models[skill].observe(int(obs.first_correct))
        else:
            models[skill].observe(int(obs.first_correct), b, 0.0)
        if kind == "proof":
            gate_item = gates.Item(item.id, item.family, VERSION, b)
            event = gates.Response(f"slot-{slot}", gate_item, obs.first_correct, True, True, True, True, True)
            assert proof[skill].update(event)
            if proof[skill].decision() == "PROVEN" and skill not in proven:
                proven.add(skill)
                # Evaluator-only toy cutoff; never used by a selector or gate.
                first_proofs.append(
                    {
                        "skill": skill,
                        "slot": slot,
                        "toy_strength": truth.skill_strength,
                        "below_toy_cutoff": truth.skill_strength < 0.6,
                    }
                )
        else:
            scheduler.observe(skill, obs.first_correct, now)
        trace.append(
            {
                "slot": slot,
                "kind": kind,
                "skill": skill,
                "item": item.id,
                "correct": obs.first_correct,
                "prediction": prediction,
                "proven": sorted(proven),
            }
        )
    results = []
    for item in probes:
        # Same fixed probe IDs and opportunities across arms; clone per probe.
        obs, truth = world.probe(
            worlds.Action(item, slots - 1 + delay, f"probe-{item.id}", feedback=False, practice=False)
        )
        results.append(
            {
                "item": item.id,
                "skill": item.skill,
                "correct": obs.first_correct,
                "probability": truth.success_probability,
                "strength": truth.skill_strength,
            }
        )
    return {
        "arm": asdict(arm),
        "seed": seed,
        "family": family,
        "memory": memory,
        "slots": slots,
        "trace": trace,
        "probes": results,
        "proven": sorted(proven),
        "first_proofs": first_proofs,
        "fresh_accuracy": mean(x["correct"] for x in results),
        "fresh_expected_accuracy": mean(x["probability"] for x in results),
        "online_brier": mean((t["prediction"] - t["correct"]) ** 2 for t in trace),
    }


def benchmark(
    seeds=(1, 2, 3),
    families=("continuous", "competency", "memorizer", "no_learning"),
    memories=("power", "mixture"),
    slots=30,
    delay=14,
):
    seeds, families, memories = tuple(seeds), tuple(families), tuple(memories)
    if any(not x or len(set(x)) != len(x) for x in (seeds, families, memories)):
        raise ValueError("seeds, families and memories must be nonempty and unique")
    matrix = arms()
    runs = [
        run_arm(arm, seed, family, memory, slots, delay)
        for family in families
        for memory in memories
        for seed in seeds
        for arm in matrix
    ]
    summaries = []
    for i, arm in enumerate(matrix):
        group = runs[i :: len(matrix)]
        baselines = runs[0 :: len(matrix)]
        by_seed = {seed: [] for seed in seeds}
        for run, baseline in zip(group, baselines, strict=True):
            by_seed[run["seed"]].append(run["fresh_accuracy"] - baseline["fresh_accuracy"])
        seed_means = {seed: mean(values) for seed, values in by_seed.items()}
        rng = random.Random(945)
        draws = sorted(mean(seed_means[rng.choice(seeds)] for _ in seeds) for _ in range(1000))
        summaries.append(
            {
                "arm": asdict(arm),
                "n": len(group),
                "fresh_accuracy": mean(r["fresh_accuracy"] for r in group),
                "fresh_expected_accuracy": mean(r["fresh_expected_accuracy"] for r in group),
                "online_brier": mean(r["online_brier"] for r in group),
                "proven_skills": mean(len(r["proven"]) for r in group),
                "first_proofs": sum(len(r["first_proofs"]) for r in group),
                "first_proofs_below_toy_cutoff": sum(p["below_toy_cutoff"] for r in group for p in r["first_proofs"]),
                "paired_fresh_accuracy_difference_vs_first": mean(
                    r["fresh_accuracy"] - b["fresh_accuracy"] for r, b in zip(group, baselines, strict=True)
                ),
                "paired_difference_seed_bootstrap_95": [draws[25], draws[975]],
            }
        )
    return {
        "label": "uncalibrated toy screening; not evidence of real learning",
        "config": {"seeds": seeds, "families": families, "memories": memories, "slots": slots, "delay": delay},
        "limitations": [
            worlds.LIMITATIONS,
            (
                "One arbitrary unit per action; probes excluded from bud"
                "get. Fixed practice/proof/review slots; early review wh"
                "en none is due."
            ),
            (
                "Authored labels are illustrative, not fitted calibratio"
                "n; proof thresholds are unvalidated and do not guarante"
                "e error control."
            ),
            (
                "PFA/LKT coefficients are fitted on a separate toy-devel"
                "opment bank and learners; no empirical-world validation"
                " is implied."
            ),
            (
                "All combinations are screened, not tuned or confirmator"
                "y; only three seed clusters give very unstable bootstra"
                "p intervals. Different selected items receive different"
                " keyed noise."
            ),
            (
                "Sealed probes use cloned worlds and do not update model"
                "s. Toy latent strength is evaluator-only and is not rea"
                "l mastery; the 0.6 proof cutoff is illustrative."
            ),
        ],
        "summaries": summaries,
        "runs": runs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--slots", type=int, default=30)
    parser.add_argument("--delay", type=int, default=14)
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()
    result = benchmark(seeds=args.seeds, slots=args.slots, delay=args.delay)
    if args.summary_only:
        del result["runs"]
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
