"""Cross additional proof controls with existing integrated toy components.

This expands the previously saved matrix without modifying its historical arms.
All outcomes remain unvalidated simulations; the run is exploratory screening.
"""

import argparse
import hashlib
import itertools
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from .extended_factorial import BELIEF, CALIBRATION, FAMILIES, MEMORIES, REVIEW, ROUTING, run_arm
from .glicko_gate import GlickoGate
from .prototype_proof import PrototypeProof
from .urnings_gate import UrningsGate

PROOF = ("glicko", "glicko_guess_aware", "urnings", "prototype_common_bar")


@dataclass(frozen=True)
class Arm:
    routing: str
    belief: str
    calibration: str
    proof: str
    review: str


def arms():
    return tuple(Arm(*x) for x in itertools.product(ROUTING, BELIEF, CALIBRATION, PROOF, REVIEW))


def factory(seed, family, memory):
    unique = int.from_bytes(hashlib.sha256(f"{seed}:{family}:{memory}".encode()).digest(), "big")

    def make(name):
        if name == "glicko":
            return GlickoGate("toy-bank-v1", ("f0", "f1"))
        if name == "glicko_guess_aware":
            return GlickoGate("toy-bank-v1", ("f0", "f1"), guess_aware=True)
        if name == "urnings":
            return UrningsGate("toy-bank-v1", ("f0", "f1"), seed=unique)
        if name == "prototype_common_bar":
            return PrototypeProof("toy-bank-v1", ("f0", "f1"), require_two_families=True)
        raise ValueError("unknown proof control")

    return make


def benchmark(seeds=(4101, 4102, 4103), families=FAMILIES, memories=MEMORIES, slots=30):
    if any(not x or len(set(x)) != len(x) for x in (seeds, families, memories)):
        raise ValueError("unique nonempty scenarios required")
    matrix = arms()
    totals = [
        {
            "arm": asdict(arm),
            "n": 0,
            "fresh_accuracy": 0.0,
            "fresh_expected_accuracy": 0.0,
            "online_brier": 0.0,
            "proven_skills": 0.0,
            "first_proofs": 0,
            "first_proofs_below_toy_cutoff": 0,
        }
        for arm in matrix
    ]
    for seed, family, memory in itertools.product(seeds, families, memories):
        make = factory(seed, family, memory)
        for arm, row in zip(matrix, totals, strict=True):
            result = run_arm(arm, seed, family, memory, slots=slots, gate_factory=make)
            row["n"] += 1
            for key in ("fresh_accuracy", "fresh_expected_accuracy", "online_brier"):
                row[key] += result[key]
            row["proven_skills"] += len(result["proven"])
            row["first_proofs"] += len(result["first_proofs"])
            row["first_proofs_below_toy_cutoff"] += sum(p["below_toy_cutoff"] for p in result["first_proofs"])
    for row in totals:
        for key in ("fresh_accuracy", "fresh_expected_accuracy", "online_brier", "proven_skills"):
            row[key] /= row["n"]
    return {
        "status": "uncalibrated toy screening only",
        "config": {"seeds": seeds, "families": families, "memories": memories, "slots": slots, "proof": PROOF},
        "counts": {
            "arms": len(matrix),
            "scenarios_per_arm": len(seeds) * len(families) * len(memories),
            "runs": len(matrix) * len(seeds) * len(families) * len(memories),
        },
        "summaries": totals,
        "limitations": [
            "Unvalidated toy learners; no real learning or mastery guarantee.",
            "Fixed practice/proof/review slots, early reviews and unit costs; no variable real time.",
            "Glicko and urnings are adapted research comparators; prototype is proof-only replay.",
            "Fixed-gain learner worlds ignore item difficulty in practice gain; routing effects are limited.",
            "Illustrative fixed thresholds, aggregate only, no uncertainty interval or held-out confirmation.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seeds", type=int, nargs="+", default=[4101, 4102, 4103])
    args = parser.parse_args()
    Path(args.output).write_text(json.dumps(benchmark(seeds=args.seeds), indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
