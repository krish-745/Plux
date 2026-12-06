"""Every number the core loop uses, in one frozen place. The decisions behind them are in README.md."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

ENGINE_VERSION = "core-loop-final-1.2"  # 1.1: IRT only (no LKT opener, no switch); 1.2: B1PL mastery, 2 levels


@dataclass(frozen=True)
class LoopConfig:
    # practice picker (core_loop/picker.py)
    target: float = 0.70  # aim each practice question at a 70% chance of a first-try right answer
    band: float = 0.20  # inside target +- band, prefer the item with fewest answers (helps calibration)
    fresh_seen_ok: bool = True  # when unseen practice items run out, reuse seen ones (oldest first)

    # IRT belief (1PL with guess floor, a = 1) predicts every first try and picks every question, from a skill's
    # first answer (IRT_REPORT.md). A new skill starts at the learner's ability on other skills. Start variance and
    # process noise were tuned on DBE-KT22 training students (experiments/kt_real_data/tune_irt.py: held-out log
    # loss 0.4291 -> 0.4278); shrink 1.0 was kept by that tuning.
    irt_var0: float = 0.5
    irt_learner_prior_shrink: float = 1.0
    # evidence weight 0.7 ** hints before the first try (prototype_2 hint_factor). DBE tuning preferred 1.0 (hints
    # discount nothing); kept at 0.7 until Funda's own answers confirm it (IRT_REPORT.md)
    irt_hint_factor: float = 0.7
    irt_reveal_weight: float = 0.5
    irt_newton_steps: int = 3
    irt_max_step: float = 0.60
    irt_process_noise: float = 0.010

    # learner-wide ability used as the prior for a new skill (XES3G5M benchmark LearnerState)
    learner_k_floor: float = 0.1

    # mastery engine for new skills: "b1pl" (mastery_b1pl.py: Proven at tau 0.80, Advanced proven at tau 0.90 on the
    # hard band + 2 hard unaided + 1 timed; experiments/mastery_bench/results/SUMMARY.md) or "s2" (the old S2
    # Signal-Elo, bar 0.75). A skill keeps the engine its stored state was made with.
    mastery_engine: str = "b1pl"
    # formats whose retries are normal (softer retry discount, no time signal in B1PL)
    long_formats: tuple[str, ...] = ("open", "code", "long", "essay", "proof", "derivation")
    # S2 only: mastery cut 0.70 (score bar 0.75), certify on a fresh unaided confirm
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
    fsrs_min_reviews: int = 1000
    fsrs_held_out_share: float = 0.25
    fsrs_margin: float = 0.002  # nats per review a refit must beat the current weights by
    fsrs_min_forgetting: float = 0.05  # recall(1 day) - recall(30 days) after one Good, or the refit is refused
    # nightly batch: runs once per night, at or after nightly_hour in nightly_tz, started by the first request after
    # that hour (scheduler.py) or by cron (`python -m experiments.core_loop_final.nightly --if-due`)
    nightly_hour: int = 3
    nightly_tz: str = "Asia/Kolkata"
    nightly_poll_minutes: int = 15  # how often one server process checks whether tonight's run is due

    extra: dict = field(default_factory=dict)

    def digest(self) -> str:
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()[:12]


DEFAULT = LoopConfig()
