"""Fixed-log FORGET-SE cold-learner and strictly unseen-item forecast comparison.

Numeric log IDs provide a provisional order, not timestamps. Sequence IDs have
unverified semantics and cannot establish a held-out course.
"""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from .forget_se import load
from .item_calibration import fit
from .predictors import BKT, Counts, Elo, GridIRT, LaplaceIRT, fit_counts
from .predictors_extra import TimeLKT, fit_bkt, fit_time_lkt
from .replay import brier_log, sequences, split


def item_split(item):
    value = int.from_bytes(hashlib.sha256(("funda-cold-item-1:" + item).encode()).digest()[:8], "big") % 100
    return "train" if value < 60 else "development" if value < 80 else "test"


def partition(histories, scenario):
    """Assign learner-disjoint rows; cold-item rows also have disjoint item IDs."""
    if scenario not in ("cold_learner", "heldout_item"):
        raise ValueError("unknown scenario")
    parts = {name: {} for name in ("train", "development", "test")}
    dropped = 0
    for key, seq in histories.items():
        group = split(key[0])
        chosen = [e for e in seq if scenario == "cold_learner" or item_split(e.item) == group]
        dropped += len(seq) - len(chosen)
        if chosen:
            parts[group][key] = chosen
    return parts, dropped


def evaluate(parts):
    train = parts["train"]
    rows = [(learner, e.item, e.binary_outcome) for (learner, _), seq in train.items() for e in seq]
    if not rows:
        raise ValueError("no training observations in scenario")
    calibration = fit(rows, version="cold-start-train-1pl")
    difficulty = calibration.difficulty
    histories = [[(difficulty[e.item], 0.0, e.binary_outcome) for e in seq] for seq in train.values()]
    pfa = fit_counts(histories)
    lkt = fit_counts(histories, recent=True)
    time_lkt = fit_time_lkt([[(d, g, y, None) for d, g, y in seq] for seq in histories])
    bkt = fit_bkt(histories)
    output = {}
    for group in ("development", "test"):
        scores = defaultdict(list)
        item_counts = Counter()
        for seq in parts[group].values():
            models = {
                "pfa": Counts(pfa),
                "lkt": Counts(lkt, True),
                "time_lkt": TimeLKT(time_lkt),
                "grid_irt": GridIRT(),
                "laplace_v055": LaplaceIRT(0.55),
                "laplace_v1": LaplaceIRT(1),
                "fast_elo": Elo(True),
                "bkt_default": BKT(),
                "bkt_fitted": BKT(*bkt),
            }
            for e in seq:
                d, y = difficulty.get(e.item, 0.0), e.binary_outcome
                kind = "seen_item" if e.item in difficulty else "unseen_item"
                item_counts[kind] += 1
                for name, model in models.items():
                    p = model.predict(d, 0.0)
                    scores[(name, "all")].append((p, y))
                    scores[(name, kind)].append((p, y))
                    if isinstance(model, Counts):
                        model.observe(y)
                    else:
                        model.observe(y, d, 0.0)
        output[group] = {
            "learners": len({key[0] for key in parts[group]}),
            "events_by_item_status": dict(item_counts),
            "metrics": {
                name: {kind: brier_log(scores[(name, kind)]) for kind in ("all", "seen_item", "unseen_item")}
                for name in sorted({name for name, _ in scores})
            },
        }
    return {
        "training_events": len(rows),
        "training_items": len(difficulty),
        "training_learners": len({u for u, _, _ in rows}),
        "parameters": {"pfa": pfa, "lkt": lkt, "time_lkt": time_lkt, "bkt_fitted": bkt},
        "evaluation": output,
    }


def run(path):
    source = Path(path)
    histories, excluded = sequences(load(source))
    scenarios = {}
    for name in ("cold_learner", "heldout_item"):
        parts, dropped = partition(histories, name)
        scenarios[name] = evaluate(parts)
        scenarios[name]["excluded_cross_partition_events"] = dropped
    return {
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "status": "exploratory fixed-log forecasts",
        "excluded": excluded,
        "scenarios": scenarios,
        "cold_course": {
            "status": "unavailable",
            "reason": "FORGET-SE course identifiers are not established; sequence_id semantics are unverified",
        },
        "limitations": [
            "Numeric log_id ordering is provisional; timestamps and elapsed time are unknown.",
            "First independent response, hints, assistance and item format are unknown.",
            "Repeated items, tied ordering tokens and partial scores are excluded conservatively.",
            "Unseen item difficulty uses a neutral prior; guessing floor zero is an assumption.",
            "Models update only after each prediction on the same observed log; no policy or mastery claim.",
            "Train, development and test learners are disjoint; heldout-item partitions also have disjoint item IDs.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", help="optional JSON output path")
    args = parser.parse_args()
    result = run(args.forget_se)
    rendered = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
