"""Paired fixed-path comparison of Glicko-style proof gates in toy worlds."""

import argparse
import json
from pathlib import Path

from .glicko_gate import GlickoGate
from .proof_matrix import make_gates, run
from .prototype_proof import PrototypeProof
from .urnings_gate import UrningsGate


def candidates(steps):
    existing = make_gates(steps)
    return {
        "fixed_4_of_5": existing["fixed_4_of_5"],
        "grid": existing["grid"],
        "conservative_elo": existing["conservative_elo"],
        "glicko": GlickoGate("v1", ("a", "b")),
        "glicko_guess_aware": GlickoGate("v1", ("a", "b"), guess_aware=True),
        "urnings_fixed_sequence": UrningsGate("v1", ("a", "b"), seed=173),
        "prototype_unconstrained": PrototypeProof("v1", ("a", "b")),
        "prototype_common_bar": PrototypeProof("v1", ("a", "b"), require_two_families=True),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--learners", type=int, default=500)
    args = parser.parse_args()
    result = run(learners=args.learners, gate_factory=candidates, unique_episode_ids=True)
    result["limitations"].append(
        "Glicko-style update is a sequential educational adaptation, not canonical Glicko-2; "
        "guess-aware and item uncertainty approximations have not been calibrated."
    )
    result["limitations"].append(
        "Prototype control replays checked-in belief and mastery functions on proof-only evidence, "
        "without prior practice, due-review state or production verification; "
        "unconstrained variant omits the two-family bar."
    )
    result["limitations"].append(
        "Urnings uses episode-local item urns, event-derived random seeds, a fixed sequence and illustrative cutoff; "
        "it is not a shared calibrated population rating or adaptive 3PL certification."
    )
    Path(args.output).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
