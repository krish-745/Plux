"""What the core loop shipped before the IRT-only change (6 Dec 2026), pinned so this study re-runs unchanged.

The study scored that version: the LKT opener with pooled XES3G5M weights, the LKT -> IRT switch, the IRT settings of
the time and the per-night anchor in items.calibrate_bank. core_loop_final has since dropped LKT and the switch and
taken the tuned settings this study found, so those pieces live here now.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

from experiments.core_loop_final.config import LoopConfig
from experiments.core_loop_final.items import ItemConfig, anchor, item_update
from experiments.core_loop_final.models import LearnerGlobal, SkillModel, sigmoid

WEIGHTS_PATH = Path(__file__).parent / "data" / "shipped_lkt_weights.json"

# IRT settings and switch thresholds as shipped (config.py before the change)
CFG = replace(LoopConfig(), irt_var0=1.0, irt_process_noise=0.030)
SWITCH_VAR_MAX = 0.50
SWITCH_MIN_CLEAN = 4
# calibration settings as shipped (items.ItemConfig before the change)
ICFG = replace(ItemConfig(), item_var0=1.0, min_n=10, item_max_shift=1.5)


def load_lkt_weights() -> tuple[float, ...]:
    return tuple(float(v) for v in json.loads(WEIGHTS_PATH.read_text())["weights"])


def lkt_features(m: SkillModel, g: LearnerGlobal, b: float) -> list[float]:
    return [1.0, b, math.log1p(m.wins), math.log1p(m.fails), m.trace,
            math.log1p(g.wins), math.log1p(g.fails), g.trace, 1.0 if m.n == 0 else 0.0]


def p_lkt(m: SkillModel, g: LearnerGlobal, b: float, c: float, weights) -> float:
    z = sum(x * w for x, w in zip(lkt_features(m, g, b), weights, strict=True))
    return c + (1 - c) * sigmoid(z)


def calibrate_bank_per_night_anchor(current, seeds, new_answers, cfg: ItemConfig):
    """items.calibrate_bank as shipped: only the items updated tonight were anchored to their seeds."""
    new_map, pending, updated = dict(current), set(), {}
    for q in sorted(new_answers):
        answers = new_answers[q]
        if not answers:
            continue
        b0, v0, n0 = current.get(q, (seeds[q], cfg.item_var0, 0))
        total = n0 + len(answers)
        if total < cfg.min_n:
            new_map.setdefault(q, (b0, v0, n0))
            pending.add(q)
            continue
        b, v = item_update(b0, v0, answers, cfg)
        new_map[q] = (b, v, total)
        updated[q] = b
    for q, b in anchor(updated, seeds).items():
        new_map[q] = (b, new_map[q][1], new_map[q][2])
    return new_map, pending
