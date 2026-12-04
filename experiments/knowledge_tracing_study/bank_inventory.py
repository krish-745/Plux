"""Read-only inventory of the locally cached Funda question-bank snapshot."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def inventory(root):
    root = Path(root)
    paths = sorted(root.glob("*/kg_questions.json"))
    if not paths:
        raise ValueError("no question files under bank root")
    rows, fingerprints = [], {}
    for path in paths:
        raw = path.read_bytes()
        fingerprints[str(path.relative_to(root))] = hashlib.sha256(raw).hexdigest()
        value = json.loads(raw)
        if not isinstance(value, list):
            raise ValueError(f"expected question array: {path}")
        rows.extend(value)
    ids = [r.get("id") for r in rows]
    difficulty = Counter(str(r.get("difficulty")) for r in rows)
    formats = Counter(str(r.get("format")) for r in rows)
    valid = sum(type(r.get("difficulty")) in (int, float) and 1 <= r["difficulty"] <= 10 for r in rows)
    return {
        "question_files": len(paths),
        "file_sha256": fingerprints,
        "question_rows": len(rows),
        "unique_question_ids": len(set(ids)),
        "missing_ids": sum(not x for x in ids),
        "duplicate_id_rows": len(ids) - len(set(ids)),
        "difficulty_values": dict(sorted(difficulty.items())),
        "numeric_1_to_10_difficulty_rows": valid,
        "format_counts": dict(sorted(formats.items())),
        "limitations": [
            "static local cache only; active database seeds and calibration versions not inspected",
            "valid authored scores are uncalibrated labels; no real response difficulty inferred",
            "bank version and question-family semantics require separate validation",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bank-root", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = inventory(args.bank_root)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
