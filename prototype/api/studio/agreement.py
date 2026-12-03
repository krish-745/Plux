"""Replay supplied labels against the same code recipe used by Studio."""

import argparse
import csv
import json
from pathlib import Path

from prototype.api.studio.catalog import TASKS
from prototype.api.studio.marking import BANDS, RECIPE_VERSION, mark

KINDS = ("mock", "viva", "roleplay")


def agreement(rows: list[dict]) -> dict:
    matrices = {kind: [[0] * len(BANDS) for _ in BANDS] for kind in KINDS}
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or any(
                not isinstance(row.get(key), str) for key in ("kind", "task_id", "answer", "reference_band")
        ):
            raise ValueError(f"row {index} requires kind, task_id, answer and reference_band strings")
        kind, label = row["kind"], row["reference_band"]
        task = TASKS.get(row["task_id"])
        if kind not in KINDS or task is None or task.kind != kind or label not in BANDS:
            raise ValueError(f"row {index} has an unknown kind, task for that kind, or reference band")
        predicted = mark(row["answer"], task.reference)["band"]
        matrices[kind][BANDS.index(label)][BANDS.index(predicted)] += 1

    result = {}
    for kind, matrix in matrices.items():
        count = sum(map(sum, matrix))
        matched = sum(matrix[i][i] for i in range(len(BANDS)))
        expected_numerator = sum(sum(row) * sum(column) for row, column in zip(matrix, zip(*matrix), strict=True))
        denominator = count ** 2 - expected_numerator
        result[kind] = {
            "count": count,
            "exact_match": matched / count if count else None,
            "cohen_kappa": (matched * count - expected_numerator) / denominator if denominator else None,
            "confusion": matrix,
        }
    return result


def _read(path: Path) -> tuple[list[dict], str]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        if path.suffix.lower() == ".csv":
            return list(csv.DictReader(handle)), "supplied_labels"
        if path.suffix.lower() == ".json":
            data = json.load(handle)
            if isinstance(data, dict) and isinstance(data.get("answers"), list):
                return data["answers"], "synthetic" if data.get("synthetic") is True else "supplied_labels"
            if isinstance(data, list):
                return data, "supplied_labels"
    raise ValueError("expected .csv rows or a .json list or object with an answers list")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", type=Path, help="CSV/JSON with kind, task_id, answer and reference_band columns")
    args = parser.parse_args()
    try:
        rows, source = _read(args.labels)
        by_kind = agreement(rows)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({"source": source, "recipe_version": RECIPE_VERSION, "bands": BANDS,
                      "confusion_axes": ["reference_band", "predicted_band"], "by_kind": by_kind}, indent=2))


if __name__ == "__main__":
    main()
