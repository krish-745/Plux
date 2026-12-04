"""Validate an integrated matrix is complete, uniquely keyed, and paired."""

import argparse
import itertools
import json
import math
from pathlib import Path

from .extended_factorial import BELIEF, CALIBRATION, PROOF, REVIEW, ROUTING


def validate(report):
    expected = set(itertools.product(ROUTING, BELIEF, CALIBRATION, PROOF, REVIEW))
    rows = report["summaries"]
    actual = [
        tuple(row["arm"][name] for name in ("routing", "belief", "calibration", "proof", "review")) for row in rows
    ]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError("matrix has missing, duplicate or unexpected configurations")
    config = report["config"]
    n = len(config["seeds"]) * len(config["families"]) * len(config["memories"])
    if any(row["n"] != n for row in rows):
        raise ValueError("unpaired or missing scenarios")
    if report["counts"]["runs"] != len(expected) * n:
        raise ValueError("run count does not match configuration")
    for row in rows:
        if any(not math.isfinite(row[k]) for k in ("fresh_accuracy", "fresh_expected_accuracy", "online_brier")):
            raise ValueError("nonfinite metric")
        if not 0 <= row["fresh_accuracy"] <= 1 or row["first_proofs_below_toy_cutoff"] > row["first_proofs"]:
            raise ValueError("invalid accuracy or proof counts")
    return {"configurations": len(expected), "scenarios_per_configuration": n, "run_count": len(expected) * n}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("report")
    args = parser.parse_args()
    print(json.dumps(validate(json.loads(Path(args.report).read_text())), indent=2))


if __name__ == "__main__":
    main()
