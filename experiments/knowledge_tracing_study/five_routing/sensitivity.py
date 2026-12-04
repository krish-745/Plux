"""Transfer FORGET-SE development handoff rules to simulated sensitivity worlds."""

import argparse
import json
from pathlib import Path

from .benchmark import simulated_experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main-results", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--learners", type=int, default=30)
    args = parser.parse_args()
    source = json.loads(Path(args.main_results).read_text())
    rules = source["real_fixed_log"]["rules"]
    result = simulated_experiment(learners=args.learners, override_rules=rules)
    result["rule_source"] = "FORGET-SE development fit; transferred to toy worlds as sensitivity, not calibrated truth"
    Path(args.output).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
