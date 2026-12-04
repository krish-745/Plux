"""Create a hash-anchored receipt of inputs and experiment implementation."""

import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def manifest(plan, data_dir):
    data_dir = Path(data_dir)
    root = Path(__file__).parent
    sources = ("forget_se.csv", "exam.csv", "SSHQ.csv", "data.zip", "archive (1).zip")
    return {
        "status": "reproducibility receipt generated after pilot runs; not prospective preregistration",
        "plan_sha256": digest(plan),
        "source_sha256": {name: digest(data_dir / name) for name in sources},
        "code_sha256": {p.name: digest(p) for p in sorted(root.glob("*.py"))},
        "result_sha256": {p.name: digest(p) for p in sorted(root.glob("results_*.json"))},
        "telemetry_sha256": {p.name: digest(p) for p in sorted(root.glob("results_*.jsonl"))},
        "snapshot_sha256": digest(root / "fixed_bank_snapshot.json"),
        "split": "source-specific SHA-256 of seed and learner ID; nominal 60/20/20",
        "privacy": "receipt contains hashes only; associated telemetry may contain pseudonymized responses",
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plan", required=True)
    p.add_argument("--data-dir", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    result = manifest(a.plan, a.data_dir)
    Path(a.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
