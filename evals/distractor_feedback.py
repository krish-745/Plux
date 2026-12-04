"""Report missing and reused wrong-option feedback in generated bank items."""

import argparse
import json
from collections.abc import Iterable
from pathlib import Path

CHOICES = ("A", "B", "C", "D")


def audit(items: Iterable[dict]) -> dict:
    """Audit bank/SPEC.md MCQs supplied as stored rows or generator output."""
    summary = dict.fromkeys((
        "items", "non_mcq_items", "unauditable_mcq_items", "audited_mcq_items",
        "wrong_choices", "questions_with_reuse", "questions_with_all_wrong_reused",
        "reused_wrong_choices", "questions_with_missing", "missing_wrong_choices",
    ), 0)
    findings = []
    unauditable = []
    for item in items:
        summary["items"] += 1
        if item.get("format") != "mcq":
            summary["non_mcq_items"] += 1
            continue

        key = item.get("answer")
        options = item.get("options")
        if key not in CHOICES or not isinstance(options, list) or len(options) != len(CHOICES):
            unauditable.append(item["id"])
            continue

        reasons = item.get("distractor_reasons")
        if not isinstance(reasons, list):
            reasons = []
        missing = []
        by_reason = {}
        for index, choice in enumerate(CHOICES):
            if choice == key:
                continue
            reason = reasons[index] if index < len(reasons) else None
            normalized = " ".join(reason.split()) if isinstance(reason, str) else ""
            if normalized:
                by_reason.setdefault(normalized, []).append(choice)
            else:
                missing.append(choice)

        reused = [choices for choices in by_reason.values() if len(choices) > 1]
        wrong_count = len(CHOICES) - 1
        reused_count = sum(map(len, reused))
        summary["audited_mcq_items"] += 1
        summary["wrong_choices"] += wrong_count
        summary["questions_with_reuse"] += bool(reused)
        summary["questions_with_all_wrong_reused"] += any(len(group) == wrong_count for group in reused)
        summary["reused_wrong_choices"] += reused_count
        summary["questions_with_missing"] += bool(missing)
        summary["missing_wrong_choices"] += len(missing)
        if missing or reused:
            findings.append({"id": item["id"], "missing_options": missing, "reused_option_groups": reused})

    summary["unauditable_mcq_items"] = len(unauditable)
    return {
        "summary": summary,
        "findings": sorted(findings, key=lambda finding: finding["id"]),
        "unauditable_mcq_ids": sorted(unauditable),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Generated bank JSONL, one item per line")
    args = parser.parse_args(argv)
    with args.path.open(encoding="utf-8") as source:
        report = audit(json.loads(line) for line in source if line.strip())
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
