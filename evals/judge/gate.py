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


def _parse_optional_str(row: dict, key: str) -> tuple[str | None, str | None]:
    """Return (stripped_string_or_None, error_message) without hashing raw values."""
    value = row.get(key)
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, f"invalid {key}: expected string, got {type(value).__name__}"
    cleaned = value.strip()
    return (cleaned or None), None


def judge_status(
    labels: str | Path | list[dict], min_kappa: float = 0.6, min_n: int = 50,
) -> JudgeStatus:
    """Count human labels in n and require min_n complete pairs for calibration."""
    rows = labels if isinstance(labels, list) else _read_rows(Path(labels))
    n = 0
    seen_reply_ids: set[str] = set()
    human_vocab: set[str] = set()
    human_labels: list[str] = []
    model_labels: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each label row must be an object")

        reply_id, err = _parse_optional_str(row, "reply_id")
        if err is not None:
            return JudgeStatus(False, None, n, err)
        if reply_id is not None:
            if reply_id in seen_reply_ids:
                return JudgeStatus(False, None, n, f"duplicate reply_id: {reply_id}")
            seen_reply_ids.add(reply_id)

        human, err = _parse_optional_str(row, "human_label")
        if err is not None:
            return JudgeStatus(False, None, n, err)

        model, err = _parse_optional_str(row, "model_label")
        if err is not None:
            return JudgeStatus(False, None, n, err)

        if human is None:
            continue

        if reply_id is None:
            return JudgeStatus(False, None, n, "missing or empty reply_id on labelled row")

        n += 1
        human_vocab.add(human)
        if model is not None:
            human_labels.append(human)
            model_labels.append(model)

    if model_labels:
        model_vocab = set(model_labels)
        if human_vocab.isdisjoint(model_vocab):
            return JudgeStatus(
                False,
                None,
                n,
                f"disjoint human and model label sets: human={sorted(human_vocab)}, model={sorted(model_vocab)}",
            )
        oov = sorted(model_vocab - human_vocab)
        if oov:
            return JudgeStatus(
                False,
                None,
                n,
                f"out-of-vocabulary model labels not in human labels: {oov}",
            )

    kappa = cohen_kappa(human_labels, model_labels)
    if n < min_n:
        return JudgeStatus(False, kappa, n, f"need {min_n} human labels, found {n}")
    if len(human_labels) < min_n:
        return JudgeStatus(
            False, kappa, n, f"need {min_n} paired labels, found {len(human_labels)} paired",
        )
    if kappa is None:
        return JudgeStatus(
            False, None, n, "kappa is undefined (expected agreement is 1; all pairs share one class)",
        )
    if not kappa >= min_kappa:
        return JudgeStatus(False, kappa, n, f"need kappa >= {min_kappa}, found {kappa}")
    return JudgeStatus(True, kappa, n, "calibrated")


def show_score(score: Score, status: JudgeStatus) -> Score | str:
    """Return the score only when calibration passes."""
    return score if status.available else "UNAVAILABLE"
