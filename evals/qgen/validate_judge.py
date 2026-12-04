"""Validate a binary evaluator against human reference labels.

The command is intentionally dependency-free so it can be used in eval jobs:

    python -m evals.qgen.validate_judge validate-evaluator labels.jsonl

Rows contain ``id``, ``label`` (reference), ``judge`` and ``split``.  The
``split-make`` mode adds a reproducible, stratified train/dev/test assignment.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path
from typing import Iterable

LABELS = {"Pass", "Fail"}
SPLITS = ("train", "dev", "test")


def load_rows(path: str | Path) -> list[dict]:
    rows: list[dict] = []
    with Path(path).open(encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{n}: invalid JSON") from exc
            if row.get("label") not in LABELS or row.get("judge") not in LABELS:
                raise ValueError(f"{path}:{n}: label and judge must be Pass or Fail")
            rows.append(row)
    return rows


def wilson(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if total <= 0:
        return (float("nan"), float("nan"))
    p = successes / total
    d = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / d
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * total)) / total) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def confusion(rows: Iterable[dict]) -> dict[str, float | int]:
    rows = list(rows)
    tp = sum(r["label"] == "Pass" and r["judge"] == "Pass" for r in rows)
    fn = sum(r["label"] == "Pass" and r["judge"] == "Fail" for r in rows)
    tn = sum(r["label"] == "Fail" and r["judge"] == "Fail" for r in rows)
    fp = sum(r["label"] == "Fail" and r["judge"] == "Pass" for r in rows)
    tpr = tp / (tp + fn) if tp + fn else float("nan")
    tnr = tn / (tn + fp) if tn + fp else float("nan")
    return {"tp": tp, "fn": fn, "tn": tn, "fp": fp, "tpr": tpr, "tnr": tnr}


def corrected_pass_rate(observed: float, tpr: float, tnr: float) -> float:
    """Rogan--Gladen prevalence correction, clipped to the unit interval."""
    den = tpr + tnr - 1
    if not math.isfinite(den) or den <= 0:
        return float("nan")
    return min(1.0, max(0.0, (observed + tnr - 1) / den))


def _judge_value(row: object) -> str:
    if isinstance(row, str):
        return row
    if isinstance(row, dict):
        return str(row.get("judge", row.get("label", "")))
    return ""


def bootstrap_ci(unlabeled: list[object], tpr: float, tnr: float, samples: int = 2000, seed: int = 42) -> tuple[float, float]:
    vals = [_judge_value(r) for r in unlabeled]
    if not vals or any(v not in LABELS for v in vals) or not math.isfinite(tpr) or not math.isfinite(tnr):
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    estimates: list[float] = []
    for _ in range(samples):
        draw = [vals[rng.randrange(len(vals))] for _ in vals]
        p_obs = sum(v == "Pass" for v in draw) / len(draw)
        estimates.append(corrected_pass_rate(p_obs, tpr, tnr))
    estimates.sort()
    return (estimates[int(0.025 * (samples - 1))], estimates[int(0.975 * (samples - 1))])


def make_split(rows: list[dict], seed: int = 42) -> list[dict]:
    """Assign rows to train/dev/test in 15/45/40 proportions, stratified by label."""
    rng = random.Random(seed)
    n = len(rows)
    targets = [round(n * .15), round(n * .45), n - round(n * .15) - round(n * .45)]
    groups = {label: [r for r in rows if r["label"] == label] for label in LABELS}
    for group in groups.values():
        rng.shuffle(group)
    assignments: dict[int, str] = {}
    # Allocate each class by largest remainder, then fill any rounding gap.
    for label, group in groups.items():
        exact = [len(group) * p for p in (.15, .45, .40)]
        counts = [math.floor(x) for x in exact]
        for i in sorted(range(3), key=lambda j: exact[j] - counts[j], reverse=True)[: len(group) - sum(counts)]:
            counts[i] += 1
        pos = 0
        for split, count in zip(SPLITS, counts):
            for row in group[pos : pos + count]:
                assignments[id(row)] = split
            pos += count
    # Rounding can leave global totals off by one; move rows while preserving labels.
    for split, target in zip(SPLITS, targets):
        current = sum(v == split for v in assignments.values())
        while current < target:
            donor = next((k for k, v in assignments.items() if v != split and sum(x == assignments[k] for x in assignments.values()) > targets[SPLITS.index(assignments[k])]), None)
            if donor is None:
                break
            assignments[donor] = split
            current += 1
    return [dict(row, split=assignments[id(row)]) for row in rows]


# Public aliases used by small eval harnesses.
stratified_split = make_split


def validate_evaluator(rows: list[dict], include_test: bool = False) -> dict[str, dict]:
    """Return confusion metrics by split (test is opt-in, like the CLI)."""
    return {
        split: confusion(r for r in rows if r.get("split") == split)
        for split in SPLITS
        if split != "test" or include_test
    }


def _read_unlabeled(path: str | Path) -> list[object]:
    vals: list[object] = []
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                try:
                    vals.append(json.loads(line))
                except json.JSONDecodeError:
                    vals.append(line.strip())
    return vals


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=("validate-evaluator",))
    ap.add_argument("file")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--unlabeled")
    ap.add_argument("--split-make", metavar="FILE")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)
    rows = load_rows(args.file)
    if args.split_make:
        out = make_split(rows, args.seed)
        with Path(args.split_make).open("w", encoding="utf-8") as fh:
            for row in out:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
        return 0
    metrics: dict[str, dict] = {}
    for split in SPLITS:
        if split == "test" and not args.final:
            continue
        c = confusion(r for r in rows if r.get("split") == split)
        metrics[split] = c
    for split, c in metrics.items():
        print(f"{split}: TPR={c['tpr']:.4f} TNR={c['tnr']:.4f}")
    if args.unlabeled:
        pooled = [r for r in rows if r.get("split") != "test" or args.final]
        c = confusion(pooled)
        observed = sum(_judge_value(r) == "Pass" for r in _read_unlabeled(args.unlabeled)) / max(1, len(_read_unlabeled(args.unlabeled)))
        estimate = corrected_pass_rate(observed, c["tpr"], c["tnr"])
        lo, hi = bootstrap_ci(_read_unlabeled(args.unlabeled), c["tpr"], c["tnr"])
        print(f"corrected_pass_rate={estimate:.4f} bootstrap95={lo:.4f},{hi:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
