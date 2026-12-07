"""Question difficulty for the core loop: the 1-10 rank to the ability scale, guessing floors, and the nightly
calibration step. Stdlib and math only, no database.

Vendored from experiments/prototype_2/item_params.py (to_b, guess_floor, adjust_guess_floor), experiments/prototype_2/
calibrate.py (Answer, item_update, anchor) and the constants from experiments/prototype_2/config.py they read, plus
the sigmoid and EPS helpers from experiments/prototype_2/belief.py. Only `min_n` (calibration threshold, taken from
experiments/core_loop/calibration.py) and `calibrate_bank` (the pure nightly step that
experiments/core_loop/calibration.py ItemBank.nightly performs in memory) are new.

Changed 6 Dec 2026 from the DBE-KT22 study (experiments/kt_real_data, IRT_REPORT.md): `calibrate_bank` anchors every
calibrated item, not only the items updated tonight. Anchoring only tonight's items put a lone update straight back on
its seed and erased most of what calibration learned (live log loss on new questions 0.4747, against 0.4378 with the
bank anchored). item_var0, min_n and item_max_shift take the values tuned there.

Pending answers: `calibrate_bank` never clears answers. An item below `min_n` total answers comes back unchanged and is
listed in `pending`. The caller must keep its answers buffered and must not advance its watermark for those items, then
pass them again next night. Answers are counted once, when the item is updated, so a re-passed buffer is not double
counted.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

EPS = 1e-9


@dataclass(frozen=True)
class ItemConfig:
    # question parameters (prototype_2 config.py 5.1)
    diff_mid: float = 5.5  # b = (difficulty - diff_mid) / diff_scale
    diff_scale: float = 1.5
    a_default: float = 1.0
    c_msq: float = 0.10
    c_open: float = 0.02  # numeric, short, long, proof, code
    c_mcq_default: float = 0.25  # an MCQ with no stored options
    a_by_format: dict[str, float] = field(default_factory=dict)
    guess_odds_by_format: dict[str, float] = field(default_factory=dict)

    # ability bounds used by item calibration (prototype_2 config.py)
    var_max: float = 1.0
    process_noise: float = 0.030

    # question calibration (prototype_2 config.py 12)
    # item_var0, item_max_shift and min_n tuned on DBE-KT22 (kt_real_data/tune_calib.py; held-out live log loss on new
    # questions 0.4258 -> 0.4239, first 100 answers 0.4582 -> 0.4470, with the bank anchored)
    item_var0: float = 4.0  # how unsure an AI-rated starting difficulty is (authored difficulty is a coarse guess)
    item_newton_steps: int = 5
    item_max_shift: float = 3.0  # largest change to one question's difficulty in one batch

    # answers needed before an item counts as calibrated (core_loop/calibration.py min_n was 10)
    min_n: int = 3


def sigmoid(x: float) -> float:
    """Numerically stable logistic function (prototype_2 belief.py)."""
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    z = math.exp(x)
    return z / (1.0 + z)


def to_b(difficulty: float | None, cfg: ItemConfig) -> float:
    """The 1 to 10 rank on the ability scale: about -3 (easiest) to +3 (hardest). None maps to 0.

    Vendored from prototype_2/item_params.py:to_b.
    """
    if difficulty is None:
        return 0.0
    return (difficulty - cfg.diff_mid) / cfg.diff_scale


def adjust_guess_floor(base: float, odds_multiplier: float) -> float:
    """Apply a format multiplier to guessing odds, preserving the effect of option count.

    Vendored from prototype_2/item_params.py:adjust_guess_floor.
    """
    if odds_multiplier == 1.0 or base in (0.0, 1.0):
        return base
    scaled_odds = base * odds_multiplier
    return scaled_odds / (1.0 - base + scaled_odds)


def guess_floor(fmt: str | None, n_options: int | None, cfg: ItemConfig) -> float:
    """The chance of a right answer with no knowledge at all, including the per-format odds adjustment.

    Vendored from prototype_2/item_params.py:guess_floor.
    """
    if fmt == "mcq":
        base = 1.0 / n_options if n_options and n_options >= 2 else cfg.c_mcq_default
    elif fmt == "msq":
        base = cfg.c_msq
    else:
        base = cfg.c_open
    return adjust_guess_floor(base, cfg.guess_odds_by_format.get(fmt or "", 1.0))


@dataclass(frozen=True)
class Answer:
    """One first-attempt response to an item.

    Vendored from prototype_2/calibrate.py:Answer.
    theta: the student's ability just before the answer
    var: the student's uncertainty then, forgetting and process noise included
    y: 1.0 right, 0.0 wrong
    w: evidence weight
    a: the item's discrimination
    c: the item's guessing floor
    """

    theta: float
    var: float
    y: float
    w: float
    a: float
    c: float


def item_update(b0: float, var0: float, answers: list[Answer], cfg: ItemConfig) -> tuple[float, float]:
    """The item's new (difficulty, uncertainty) from its prior and a batch of answers. Order-independent.

    Vendored from prototype_2/calibrate.py:item_update. Newton steps on a 3PL likelihood with a Gaussian prior
    around b0; discrimination is discounted by the learner's uncertainty (a_eff = a / sqrt(1 + pi a^2 var / 8));
    each run moves b by at most cfg.item_max_shift.
    """

    def grad_info(b: float) -> tuple[float, float]:
        g = info = 0.0
        for x in answers:
            a_eff = x.a / math.sqrt(1 + math.pi * x.a * x.a * x.var / 8)
            L = sigmoid(a_eff * (x.theta - b))
            P = x.c + (1 - x.c) * L
            denom = max(P * (1 - P), EPS)
            slope = -(1 - x.c) * a_eff * L * (1 - L)  # dP/db: a harder item lowers the chance of a right answer
            g += x.w * (x.y - P) * slope / denom
            info += x.w * slope * slope / denom
        return g, info

    b = b0
    for _ in range(cfg.item_newton_steps):
        g, info = grad_info(b)
        b += (g - (b - b0) / var0) / (1 / var0 + info)
        b = min(max(b, b0 - cfg.item_max_shift), b0 + cfg.item_max_shift)
    return b, 1 / (1 / var0 + grad_info(b)[1])


def anchor(new_b: dict[str, float], seeds: dict[str, float]) -> dict[str, float]:
    """Shift every item in new_b by the same amount so that mean(b - seed) over new_b is zero.

    Vendored from prototype_2/calibrate.py:anchor (which returns the shift too; here only the shifted values are
    returned). Pass only the calibrated items, so the scale moves against the seeds and never all together.
    An empty mapping is returned unchanged.
    """
    if not new_b:
        return {}
    shift = sum(b - seeds[q] for q, b in new_b.items()) / len(new_b)
    return {q: b - shift for q, b in new_b.items()}


def calibrate_bank(
    current: dict[str, tuple[float, float, int]],
    seeds: dict[str, float],
    new_answers: dict[str, list[Answer]],
    cfg: ItemConfig,
) -> tuple[dict[str, tuple[float, float, int]], set[str]]:
    """One nightly calibration step over the whole bank. Pure: no I/O.

    current: item_id -> (b, var, n_answers_total), where n counts answers already used in updates.
    seeds: item_id -> frozen seed difficulty, used to anchor and as the start for an item not in `current`.
    new_answers: item_id -> the answers to use now (the caller's buffer since the last update, including any kept
        from earlier nights that are still pending).

    For each item with answers: total = n + len(answers). If total < cfg.min_n, the item is returned unchanged and
    added to `pending`, so the caller keeps its answers and does not advance its watermark for it. Otherwise
    (b, var) is updated with item_update from the item's current state, and n becomes total. After the updates every
    calibrated item (n >= cfg.min_n, with a seed) is anchored to its seed together (anchor), so the bank's scale
    stays tied to the seeds while each item keeps what it learned relative to the others. Items with no answers
    tonight can shift with the anchor; their var and n are unchanged.

    Returns (new_map, pending).
    """
    new_map: dict[str, tuple[float, float, int]] = dict(current)
    pending: set[str] = set()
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

    bank = {q: b for q, (b, _v, n) in new_map.items() if n >= cfg.min_n and q in seeds}
    for q, b in anchor(bank, seeds).items():
        _, v, n = new_map[q]
        new_map[q] = (b, v, n)

    return new_map, pending
