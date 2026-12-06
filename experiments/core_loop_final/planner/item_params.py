"""Question -> (a, b, c), a skill's reference difficulty b_ref (ARCHITECTURE.md 5.1), and the versioned question
difficulties the engine reads (section 12). No database access."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from statistics import median

from experiments.core_loop_final.planner.config import Config

OPEN_FORMATS = {"numeric", "short", "long", "proof", "code"}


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
        base = 1.0 / n_options if n_options and n_options >= 2 else cfg.c_mcq_default
    elif fmt == "msq":
        base = cfg.c_msq
    else:
        base = cfg.c_open
    return adjust_guess_floor(base, cfg.guess_odds_by_format.get(fmt or "", 1.0))


def adjust_guess_floor(base: float, odds_multiplier: float) -> float:
    """Apply a format multiplier to guessing odds, preserving the effect of option count."""
    if odds_multiplier == 1.0 or base in (0.0, 1.0):
        return base
    scaled_odds = base * odds_multiplier
    return scaled_odds / (1.0 - base + scaled_odds)


def item_params(question_id: str, difficulty: float | None, fmt: str | None, n_options: int | None,
                cfg: Config) -> ItemParams:
    a = cfg.a_by_format.get(fmt or "", cfg.a_default)
    return ItemParams(question_id, a, to_b(difficulty, cfg), guess_floor(fmt, n_options, cfg), fmt or "")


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
