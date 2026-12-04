"""Inspect supplied real data without exporting individual student records."""

from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import zipfile
from pathlib import Path


def checksum(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def id_audit(rows):
    groups = collections.defaultdict(list)
    for row in rows:
        groups[row["user_id"]].append(tuple(sorted((k, v) for k, v in row.items() if k != "user_id")))
    return {
        "rows": len(rows),
        "distinct_ids": len(groups),
        "duplicate_ids": sum(len(v) > 1 for v in groups.values()),
        "conflicting_ids": sum(len(set(v)) > 1 for v in groups.values() if len(v) > 1),
    }


def audit(directory):
    directory = Path(directory)
    result = {
        "files": {},
        "limitations": [
            "log_id is de-identified; ordering and time units require source verification before using elapsed time.",
            "Exam and survey records with conflicting identifiers cannot be safely joined to quiz records.",
            "Fractional quiz scores are not binary first-response outcomes.",
        ],
    }
    tables = {}
    for name in ("forget_se.csv", "exam.csv", "SSHQ.csv"):
        path = directory / name
        columns, rows = read_csv(path)
        tables[name] = rows
        summary = {"rows": len(rows), "distinct_ids": len({r["user_id"] for r in rows})}
        if name != "forget_se.csv":
            summary = id_audit(rows)
        result["files"][name] = {"sha256": checksum(path), "columns": columns, **summary}
    rows = tables["forget_se.csv"]
    result["files"]["forget_se.csv"].update(
        {
            "items": len({r["qid"] for r in rows}),
            "skills": len({r["sequence_id"] for r in rows}),
            "binary_responses": sum(r["correct"] in ("0", "1") for r in rows),
            "fractional_responses": sum(r["correct"] not in ("0", "1") for r in rows),
            "learner_item_pairs": len({(r["user_id"], r["qid"]) for r in rows}),
        }
    )
    for name in ("data.zip", "archive (1).zip"):
        path = directory / name
        with zipfile.ZipFile(path) as archive:
            members = [i for i in archive.infolist() if not i.is_dir()]
            result["files"][name] = {
                "sha256": checksum(path),
                "members": len(members),
                "uncompressed_bytes": sum(i.file_size for i in members),
            }
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data-dir", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()
    report = audit(args.data_dir)
    Path(args.output).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
