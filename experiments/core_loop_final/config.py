"""Every number the core loop uses, in one frozen place. The decisions behind them are in README.md."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

ENGINE_VERSION = "core-loop-final-1.0"


@dataclass(frozen=True)
class LoopConfig:
    # practice picker (core_loop/picker.py)
    target: float = 0.70  # aim each practice question at a 70% chance of a first-try right answer
    band: float = 0.20  # inside target +- band, prefer the item with fewest answers (helps calibration)
    fresh_seen_ok: bool = True  # when unseen practice items run out, reuse seen ones (oldest first)

    # LKT -> IRT switch, per (learner, skill), only while the nightly evidence gate allows IRT
    irt_var_max: float = 0.50
    irt_min_clean_calibrated: int = 4
    irt_min_fresh_calibrated: int = 3

    # IRT belief (1PL with guess floor, a = 1). A new skill starts at the learner's ability on other skills
    # (XES3G5M cold-start benchmark: shrink 1.0 and start variance 1.0 chosen on development learners).
    irt_var0: float = 1.0
    irt_learner_prior_shrink: float = 1.0
    irt_hint_factor: float = 0.7  # evidence weight 0.7 ** hints before the first try (prototype_2 hint_factor)
    irt_reveal_weight: float = 0.5
    irt_newton_steps: int = 3
    irt_max_step: float = 0.60
    irt_process_noise: float = 0.030

    # learner-wide ability used as the prior for a new skill (XES3G5M benchmark LearnerState)
    learner_k_floor: float = 0.1

    # mastery: S2 Signal-Elo, mastery cut 0.70 (score bar 0.75), certify on a fresh unaided confirm
    mastery_cut: float = 0.70

    # reviews: FSRS-6, desired retention 0.90, two-strike retention for proven skills
    desired_retention: float = 0.90
    slow_ratio: float = 1.5  # an answer slower than 1.5x expected is graded Hard
    review_check: str = "daily"  # daily: a review is due once its due time is before the start of today; live: any time
    card_starts: str = "proof"  # proof: the FSRS card starts (Good) when the skill is proven; first_answer: at practice

    # nightly jobs
    calib_min_n: int = 10  # first-try answers before an item counts as calibrated
    fsrs_min_reviews: int = 1000
    fsrs_held_out_share: float = 0.25
    lkt_min_answers: int = 5000
    lkt_held_out_share: float = 0.25
    lkt_margin: float = 0.002  # nats per answer a refit must win by
    gate_min_pairs: int = 500  # answers where both LKT and IRT predicted, before IRT may take over
    gate_window_days: int = 30
    gate_margin: float = 0.0  # IRT may take over when its log loss <= LKT's - margin

    extra: dict = field(default_factory=dict)

    def digest(self) -> str:
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()[:12]


DEFAULT = LoopConfig()
