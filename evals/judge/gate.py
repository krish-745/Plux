"""Expose judge scores once human–model agreement is calibrated."""
from __future__ import annotations

import csv
from dataclasses import dataclass
import json
from pathlib import Path
from typing import TypeVar

from evals.judge.kappa import cohen_kappa

Score = TypeVar("Score")


@dataclass
class JudgeStatus:
    available: bool
    kappa: float | None
    n: int
    reason: str


def _read_rows(path: Path) -> list[dict]:
    suffix = path.suffix.lower()
    if suffix not in (".csv", ".jsonl"):
        raise ValueError("labels must be a .csv or .jsonl file")
    with path.open(encoding="utf-8-sig", newline="") as file:
        if suffix == ".csv":
            return list(csv.DictReader(file))
        return [json.loads(line) for line in file if line.strip()]


def _label(row: dict, key: str):
    value = row.get(key)
    return (value.strip() or None) if isinstance(value, str) else value


def judge_status(
    labels: str | Path | list[dict], min_kappa: float = 0.6, min_n: int = 50,
) -> JudgeStatus:
    """Count human labels in n and require min_n complete pairs for calibration."""
    rows = labels if isinstance(labels, list) else _read_rows(Path(labels))
    n = 0
    human_labels = []
    model_labels = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each label row must be an object")
        human = _label(row, "human_label")
        if human is None:
            continue
        n += 1
        model = _label(row, "model_label")
        if model is not None:
            human_labels.append(human)
            model_labels.append(model)

    kappa = cohen_kappa(human_labels, model_labels)
    if n < min_n:
        return JudgeStatus(False, kappa, n, f"need {min_n} human labels, found {n}")
    if len(human_labels) < min_n:
        return JudgeStatus(
            False, kappa, n, f"need {min_n} paired labels, found {len(human_labels)} paired",
        )
    if kappa is None or not kappa >= min_kappa:
        return JudgeStatus(False, kappa, n, f"need kappa >= {min_kappa}, found {kappa}")
    return JudgeStatus(True, kappa, n, "calibrated")


def show_score(score: Score, status: JudgeStatus) -> Score | str:
    """Return the score only when calibration passes."""
    return score if status.available else "UNAVAILABLE"
