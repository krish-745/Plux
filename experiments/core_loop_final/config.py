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

    # stuck (wheel-spinning) detector: a skill is stuck when practice keeps missing and mastery does not move
    stuck_min_attempts: int = 5  # practice answers on the skill (this episode) before it can be flagged
    stuck_window: int = 4  # look at the last 4 practice answers
    stuck_max_right: float = 0.25  # at most 1 of the last 4 right on the first try ...
    stuck_min_gain: float = 0.05  # ... and the mastery score rose by less than this over the window
    # flag only; moving a stuck learner on cost proofs in the sim (no missing-prereq model)
    stuck_redirect: bool = False

    # learning resources (resources.py): how many to show, when a miss run triggers scaffolding, and minute caps
    res_max: int = 2
    res_scaffold_window: int = 3  # look at the last 3 practice first tries ...
    res_scaffold_misses: int = 2  # ... and 2 misses show scaffold material
    res_lapse_window: int = 3  # a lapse refresher only in the first 3 practice answers of the episode
    res_prereq_bar: float = 0.60  # stuck: a prerequisite below this score is sent to first
    res_completed_cooldown_days: int = 14  # a completed resource goes behind the others for this long
    res_cap_primer: float = 10.0  # minutes: longer resources are dropped unless nothing else fits
    res_cap_scaffold: float = 8.0
    res_cap_lapse: float = 8.0
    res_cap_stuck: float = 15.0

    # reviews: FSRS-7 (fsrs7.py, every answer incl. same-day), desired retention 0.90, two-strike retention
    desired_retention: float = 0.90
    slow_ratio: float = 1.5  # an answer slower than 1.5x expected is graded Hard
    rapid_ratio: float = 0.15  # first try faster than 15% of expected time ...
    rapid_min_ms: int = 2000  # ... with a 2 s floor
    rapid_guess_floor: float = 0.10  # right-and-fast counts only where a guess is plausible (c >= 0.10)
    review_target: float = 0.90  # review and second-strike questions: a learner who remembers should pass (FSRS 0.90)
    review_band: float = 0.08  # an unseen item this close to review_target is preferred to a closer seen one
    review_check: str = "daily"  # daily: a review is due once its due time is before the start of today; live: any time
    card_starts: str = "proof"  # proof: the FSRS card starts (Good) when the skill is proven; first_answer: at practice

    # nightly jobs
    calib_min_n: int = 10  # first-try answers before an item counts as calibrated
    fsrs_min_reviews: int = 1000
    fsrs_held_out_share: float = 0.25
    fsrs_margin: float = 0.002  # nats per review a refit must beat the current weights by
    fsrs_min_forgetting: float = 0.05  # recall(1 day) - recall(30 days) after one Good, or the refit is refused
    # nightly batch: runs once per night, at or after nightly_hour in nightly_tz, started by the first request after
    # that hour (scheduler.py) or by cron (`python -m experiments.core_loop_final.nightly --if-due`)
    nightly_hour: int = 3
    nightly_tz: str = "Asia/Kolkata"
    nightly_poll_minutes: int = 15  # how often one server process checks whether tonight's run is due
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
