"""Question -> (a, b, c), a skill's reference difficulty b_ref (ARCHITECTURE.md 5.1), and the versioned question
difficulties the engine reads (section 12). No database access."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Callable
from dataclasses import dataclass
from statistics import median

from prototype.api.engine2.config import Config

OPEN_FORMATS = {"numeric", "short", "long", "proof", "code"}
CALIBRATED_ANSWERS = 30
MIN_PERCENTILE_ITEMS = 5


def calibration(item_ids, rows: dict[str, tuple[float, float, int]]) -> dict[str, dict]:
    """Per-item calibration and the midrank percentile within this unit."""
    counts = {item: rows.get(item, (0, 0, 0))[2] for item in item_ids}
    calibrated = {item: rows[item][0] for item, count in counts.items() if count >= CALIBRATED_ANSWERS}
    ranks = sorted(calibrated.values())
    out = {}
    for item, count in counts.items():
        percentile = None
        if item in calibrated and len(ranks) >= MIN_PERCENTILE_ITEMS:
            b = calibrated[item]
            percentile = 50 * (bisect_left(ranks, b) + bisect_right(ranks, b) - 1) / (len(ranks) - 1)
        out[item] = {"n_answers": count, "calibrated": item in calibrated, "percentile": percentile}
    return out


@dataclass(frozen=True)
class ItemParams:
    question_id: str
    a: float
    b: float
    c: float
    format: str


def to_b(difficulty: float | None, cfg: Config) -> float:
    """The 1 to 10 rank in kg_questions.difficulty on the ability scale: about -3 (easiest) to +3 (hardest)."""
    if difficulty is None:
        return 0.0
    return (difficulty - cfg.diff_mid) / cfg.diff_scale


def guess_floor(fmt: str | None, n_options: int | None, cfg: Config) -> float:
    """The chance of a right answer with no knowledge at all."""
    if fmt == "mcq":
        return 1.0 / n_options if n_options and n_options >= 2 else cfg.c_mcq_default
    if fmt == "msq":
        return cfg.c_msq
    return cfg.c_open


def item_params(question_id: str, difficulty: float | None, fmt: str | None, n_options: int | None,
                cfg: Config) -> ItemParams:
    return ItemParams(question_id, cfg.a_default, to_b(difficulty, cfg), guess_floor(fmt, n_options, cfg), fmt or "")


def b_ref(skill_bs: list[float], course_bs: list[float]) -> float:
    """The skill's median question difficulty; with no questions, its course's median; then the overall middle (0)."""
    if skill_bs:
        return float(median(skill_bs))
    if course_bs:
        return float(median(course_bs))
    return 0.0


class ItemBank:
    """Each question's difficulty under one version (ARCHITECTURE.md section 12): its calibrated value when the
    version has one, else its frozen seed. `on_missing` is called for a question with no seed yet (a question stream
    4 added after this bank was built); the live engine seeds it there, a replay just computes it."""

    def __init__(self, version: int, calibrated: dict[str, float], seeds: dict[str, float],
                 on_missing: Callable[[str], float]):
        self.version = version
        self.calibrated, self.seeds, self.on_missing = calibrated, dict(seeds), on_missing

    def b(self, question_id: str) -> float:
        if question_id in self.calibrated:
            return self.calibrated[question_id]
        if question_id not in self.seeds:
            self.seeds[question_id] = self.on_missing(question_id)
        return self.seeds[question_id]
