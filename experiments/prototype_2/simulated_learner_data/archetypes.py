"""Heterogeneous cognitive learner archetypes and independent trait sampling.

Designed purely from educational psychology / cognitive skill-acquisition concepts
(power/exponential/S-curve/plateau learning curves, dual-trace memory decay,
relearning savings, slip/guess errors, systematic misconceptions, hint scaffolding,
and metacognitive calibration) without consulting any mastery engine implementation.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


ARCHETYPES: tuple[str, ...] = (
    "fast_exponential",
    "gradual_power",
    "s_curve_aha",
    "step_plateau",
    "fragile_crammer",
    "slow_durable",
    "careless_erratic",
    "guesser_rusher",
    "hint_dependent_scaffolder",
    "prerequisite_gapped",
    "misconception_prone",
    "rusty_returner",
    "miscalibrated_overconfident",
    "miscalibrated_underconfident",
    "intermittent_inconsistent",
)


@dataclass(frozen=True)
class LearnerCognitiveProfile:
    """Private latent cognitive and behavioral traits of a synthetic learner."""

    learner_id: str
    split: str  # "development" | "evaluation"
    archetype: str
    curve_family: str  # "exponential" | "power" | "s_curve_aha" | "step_plateau" | "fragile_crammer" | "slow_durable" | "rusty_savings"
    seed: int

    # Domain baselines in [0, 1]
    base_aptitude_csx09: float
    base_aptitude_csx07: float

    # Acquisition parameters
    learning_rate: float           # conceptual gain rate per effective opportunity
    power_alpha: float             # diminishing-returns exponent for power curves
    aha_threshold: float           # insight accumulator threshold for s_curve_aha
    activation_gain: float         # short-term procedural activation spike
    spacing_bonus: float           # multiplier on conceptual gain across separate sessions

    # Memory / forgetting parameters (dual-trace)
    act_tau_hours: float           # short-term working memory half-life scale (hours)
    decay_tau_days: float          # conceptual schema retention constant (days)
    decay_nu: float                # stretched exponential exponent in (0.55, 1.0]
    consolidation_growth: float    # stability expansion per spaced retrieval

    # Behavioral & execution parameters
    slip_prob: float               # careless mistake probability despite mastery
    guess_rusher_prob: float       # rapid-guess probability on intimidating/impatient items
    help_seeking: float            # propensity to ask for nudge/step hints (0..1)
    hint_transfer_eff: float       # conceptual learning retention when helped by hints
    scaffolding_dependency: float  # drop when hints are unavailable (assessments)
    persistence: float             # willingness to retry after errors vs skip/abandon
    speed_factor: float            # time multiplier (<1 fast, >1 slow deliberate)
    fatigue_sensitivity: float     # accuracy/speed degradation late in long sessions

    # Schedule & metacognition
    attendance_rate: float         # probability of attending an available study window
    self_report_bias: float        # shift on self-report scale (-1 underconfident .. +1 overconfident)
    unreported_self_prob: float    # probability of leaving course self_report null / unknown
    telemetry_missing_prob: float  # probability active_ms is unobserved (null)

    # Skill-specific anomalies
    gapped_skills: tuple[str, ...] = ()
    misconception_skills: dict[str, float] = field(default_factory=dict)
    skill_offsets: dict[str, float] = field(default_factory=dict)
    dormant_skills: dict[str, float] = field(default_factory=dict)

    def to_json(self) -> dict:
        return {
            "learner_id": self.learner_id,
            "split": self.split,
            "archetype": self.archetype,
            "curve_family": self.curve_family,
            "seed": self.seed,
            "base_aptitude_csx09": round(self.base_aptitude_csx09, 4),
            "base_aptitude_csx07": round(self.base_aptitude_csx07, 4),
            "learning_rate": round(self.learning_rate, 4),
            "power_alpha": round(self.power_alpha, 4),
            "aha_threshold": round(self.aha_threshold, 4),
            "activation_gain": round(self.activation_gain, 4),
            "spacing_bonus": round(self.spacing_bonus, 4),
            "act_tau_hours": round(self.act_tau_hours, 4),
            "decay_tau_days": round(self.decay_tau_days, 4),
            "decay_nu": round(self.decay_nu, 4),
            "consolidation_growth": round(self.consolidation_growth, 4),
            "slip_prob": round(self.slip_prob, 4),
            "guess_rusher_prob": round(self.guess_rusher_prob, 4),
            "help_seeking": round(self.help_seeking, 4),
            "hint_transfer_eff": round(self.hint_transfer_eff, 4),
            "scaffolding_dependency": round(self.scaffolding_dependency, 4),
            "persistence": round(self.persistence, 4),
            "speed_factor": round(self.speed_factor, 4),
            "fatigue_sensitivity": round(self.fatigue_sensitivity, 4),
            "attendance_rate": round(self.attendance_rate, 4),
            "self_report_bias": round(self.self_report_bias, 4),
            "unreported_self_prob": round(self.unreported_self_prob, 4),
            "telemetry_missing_prob": round(self.telemetry_missing_prob, 4),
            "gapped_skills": list(self.gapped_skills),
            "misconception_skills": {k: round(v, 4) for k, v in sorted(self.misconception_skills.items())},
            "dormant_skills": {k: round(v, 4) for k, v in sorted(self.dormant_skills.items())},
        }


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def sample_learner_profile(
    learner_id: str,
    split: str,
    archetype: str,
    skills: list[dict],
    seed: int,
) -> LearnerCognitiveProfile:
    """Sample a rich cognitive & behavioral learner profile for a given archetype."""
    rng = random.Random(seed)

    # Correlated domain affinities (discrete math vs digital logic)
    general = rng.gauss(0.0, 0.14)
    tilt = rng.gauss(0.0, 0.10)

    # Baseline defaults (gradual_power-like center, customized below per archetype)
    curve_family = "power"
    apt_09 = _clamp(0.32 + general + tilt, 0.08, 0.78)
    apt_07 = _clamp(0.32 + general - tilt, 0.08, 0.78)
    lr = rng.uniform(0.18, 0.28)
    power_alpha = rng.uniform(0.25, 0.42)
    aha_threshold = rng.uniform(1.8, 3.0)
    act_gain = rng.uniform(0.22, 0.34)
    spacing_bonus = rng.uniform(1.25, 1.55)
    act_tau_h = rng.uniform(10.0, 18.0)
    decay_tau_d = rng.uniform(20.0, 36.0)
    decay_nu = rng.uniform(0.75, 0.92)
    consolidation_growth = rng.uniform(0.38, 0.58)

    slip_prob = rng.uniform(0.03, 0.07)
    guess_rusher_prob = rng.uniform(0.02, 0.07)
    help_seeking = rng.uniform(0.30, 0.55)
    hint_transfer_eff = rng.uniform(0.75, 0.92)
    scaffolding_dep = rng.uniform(0.04, 0.10)
    persistence = rng.uniform(0.55, 0.80)
    speed_factor = rng.uniform(0.85, 1.15)
    fatigue_sens = rng.uniform(0.05, 0.14)
    attendance_rate = rng.uniform(0.82, 0.96)
    self_report_bias = rng.uniform(-0.12, 0.12)
    unreported_self_prob = 0.14
    telemetry_missing_prob = 0.022

    gapped_skills: tuple[str, ...] = ()
    misconception_skills: dict[str, float] = {}
    dormant_skills: dict[str, float] = {}

    if archetype == "fast_exponential":
        curve_family = "exponential"
        apt_09 = _clamp(0.42 + general + tilt, 0.22, 0.85)
        apt_07 = _clamp(0.42 + general - tilt, 0.22, 0.85)
        lr = rng.uniform(0.32, 0.46)
        act_gain = rng.uniform(0.30, 0.44)
        decay_tau_d = rng.uniform(24.0, 44.0)
        help_seeking = rng.uniform(0.12, 0.30)
        persistence = rng.uniform(0.68, 0.88)
        speed_factor = rng.uniform(0.58, 0.82)
        slip_prob = rng.uniform(0.02, 0.05)

    elif archetype == "gradual_power":
        curve_family = "power"

    elif archetype == "s_curve_aha":
        curve_family = "s_curve_aha"
        apt_09 = _clamp(0.20 + general + tilt, 0.08, 0.52)
        apt_07 = _clamp(0.20 + general - tilt, 0.08, 0.52)
        lr = rng.uniform(0.30, 0.42)
        aha_threshold = rng.uniform(2.3, 3.6)
        decay_tau_d = rng.uniform(26.0, 44.0)
        help_seeking = rng.uniform(0.45, 0.72)
        persistence = rng.uniform(0.70, 0.90)
        speed_factor = rng.uniform(1.00, 1.32)

    elif archetype == "step_plateau":
        curve_family = "step_plateau"
        lr = rng.uniform(0.26, 0.36)
        spacing_bonus = rng.uniform(1.45, 1.85)
        decay_tau_d = rng.uniform(24.0, 40.0)
        persistence = rng.uniform(0.62, 0.84)

    elif archetype == "fragile_crammer":
        curve_family = "fragile_crammer"
        lr = rng.uniform(0.10, 0.16)
        act_gain = rng.uniform(0.48, 0.68)
        spacing_bonus = rng.uniform(1.90, 2.60)
        act_tau_h = rng.uniform(3.5, 7.5)
        decay_tau_d = rng.uniform(3.8, 7.5)
        decay_nu = rng.uniform(0.88, 1.00)
        consolidation_growth = rng.uniform(0.18, 0.32)
        speed_factor = rng.uniform(0.75, 1.00)
        help_seeking = rng.uniform(0.20, 0.42)

    elif archetype == "slow_durable":
        curve_family = "slow_durable"
        apt_09 = _clamp(0.24 + general + tilt, 0.10, 0.58)
        apt_07 = _clamp(0.24 + general - tilt, 0.10, 0.58)
        lr = rng.uniform(0.14, 0.20)
        act_gain = rng.uniform(0.14, 0.22)
        decay_tau_d = rng.uniform(60.0, 105.0)
        decay_nu = rng.uniform(0.60, 0.76)
        consolidation_growth = rng.uniform(0.60, 0.85)
        speed_factor = rng.uniform(1.30, 1.75)
        persistence = rng.uniform(0.78, 0.95)
        help_seeking = rng.uniform(0.38, 0.65)
        slip_prob = rng.uniform(0.015, 0.04)

    elif archetype == "careless_erratic":
        curve_family = "power"
        apt_09 = _clamp(0.38 + general + tilt, 0.18, 0.78)
        apt_07 = _clamp(0.38 + general - tilt, 0.18, 0.78)
        lr = rng.uniform(0.22, 0.34)
        slip_prob = rng.uniform(0.14, 0.24)
        speed_factor = rng.uniform(0.60, 0.86)
        persistence = rng.uniform(0.70, 0.90)
        fatigue_sens = rng.uniform(0.12, 0.24)

    elif archetype == "guesser_rusher":
        curve_family = "exponential"
        apt_09 = _clamp(0.24 + general + tilt, 0.08, 0.56)
        apt_07 = _clamp(0.24 + general - tilt, 0.08, 0.56)
        lr = rng.uniform(0.14, 0.24)
        guess_rusher_prob = rng.uniform(0.36, 0.62)
        help_seeking = rng.uniform(0.04, 0.18)
        persistence = rng.uniform(0.18, 0.38)
        speed_factor = rng.uniform(0.52, 0.78)
        slip_prob = rng.uniform(0.07, 0.13)

    elif archetype == "hint_dependent_scaffolder":
        curve_family = "power"
        apt_09 = _clamp(0.28 + general + tilt, 0.12, 0.62)
        apt_07 = _clamp(0.28 + general - tilt, 0.12, 0.62)
        lr = rng.uniform(0.18, 0.28)
        help_seeking = rng.uniform(0.72, 0.95)
        hint_transfer_eff = rng.uniform(0.62, 0.80)
        scaffolding_dep = rng.uniform(0.16, 0.28)
        persistence = rng.uniform(0.62, 0.86)
        speed_factor = rng.uniform(1.05, 1.38)

    elif archetype == "prerequisite_gapped":
        curve_family = "power"
        apt_09 = _clamp(0.46 + general + tilt, 0.28, 0.76)
        apt_07 = _clamp(0.46 + general - tilt, 0.28, 0.76)
        lr = rng.uniform(0.22, 0.34)
        # Pick 2-3 root/early skills in each course that have downstream dependents
        dependents_count = {s["skill_id"]: 0 for s in skills}
        for s in skills:
            for p in s["prerequisites"]:
                dependents_count[p] = dependents_count.get(p, 0) + 1
        foundational = [s["skill_id"] for s in skills if dependents_count[s["skill_id"]] >= 1]
        rng.shuffle(foundational)
        gapped_skills = tuple(sorted(foundational[: rng.randint(4, 6)]))

    elif archetype == "misconception_prone":
        curve_family = "power"
        apt_09 = _clamp(0.36 + general + tilt, 0.18, 0.72)
        apt_07 = _clamp(0.36 + general - tilt, 0.18, 0.72)
        lr = rng.uniform(0.20, 0.30)
        all_sids = [s["skill_id"] for s in skills]
        chosen = rng.sample(all_sids, k=rng.randint(3, 5))
        misconception_skills = {sid: rng.uniform(0.45, 0.75) for sid in sorted(chosen)}

    elif archetype == "rusty_returner":
        curve_family = "rusty_savings"
        apt_09 = _clamp(0.20 + general + tilt, 0.10, 0.42)
        apt_07 = _clamp(0.20 + general - tilt, 0.10, 0.42)
        lr = rng.uniform(0.20, 0.30)
        act_gain = rng.uniform(0.30, 0.45)
        decay_tau_d = rng.uniform(22.0, 38.0)
        self_report_bias = rng.uniform(0.10, 0.35)
        for s in skills:
            if rng.random() < 0.70:
                dormant_skills[s["skill_id"]] = rng.uniform(0.55, 0.85)

    elif archetype == "miscalibrated_overconfident":
        curve_family = "power"
        apt_09 = _clamp(0.16 + 0.4 * general + tilt, 0.06, 0.34)
        apt_07 = _clamp(0.16 + 0.4 * general - tilt, 0.06, 0.34)
        lr = rng.uniform(0.14, 0.22)
        self_report_bias = rng.uniform(0.55, 0.90)
        unreported_self_prob = 0.0
        help_seeking = rng.uniform(0.08, 0.24)
        speed_factor = rng.uniform(0.65, 0.90)
        slip_prob = rng.uniform(0.06, 0.11)

    elif archetype == "miscalibrated_underconfident":
        curve_family = "exponential"
        apt_09 = _clamp(0.56 + 0.5 * general + tilt, 0.42, 0.86)
        apt_07 = _clamp(0.56 + 0.5 * general - tilt, 0.42, 0.86)
        lr = rng.uniform(0.26, 0.40)
        self_report_bias = rng.uniform(-0.90, -0.55)
        unreported_self_prob = 0.10
        help_seeking = rng.uniform(0.35, 0.60)
        speed_factor = rng.uniform(0.85, 1.15)

    elif archetype == "intermittent_inconsistent":
        curve_family = "power"
        lr = rng.uniform(0.18, 0.30)
        attendance_rate = rng.uniform(0.50, 0.68)
        decay_tau_d = rng.uniform(16.0, 30.0)
        persistence = rng.uniform(0.45, 0.72)

    skill_offsets = {s["skill_id"]: _clamp(rng.gauss(0.0, 0.11), -0.25, 0.25) for s in skills}

    return LearnerCognitiveProfile(
        learner_id=learner_id,
        split=split,
        archetype=archetype,
        curve_family=curve_family,
        seed=seed,
        base_aptitude_csx09=apt_09,
        base_aptitude_csx07=apt_07,
        learning_rate=lr,
        power_alpha=power_alpha,
        aha_threshold=aha_threshold,
        activation_gain=act_gain,
        spacing_bonus=spacing_bonus,
        act_tau_hours=act_tau_h,
        decay_tau_days=decay_tau_d,
        decay_nu=decay_nu,
        consolidation_growth=consolidation_growth,
        slip_prob=slip_prob,
        guess_rusher_prob=guess_rusher_prob,
        help_seeking=help_seeking,
        hint_transfer_eff=hint_transfer_eff,
        scaffolding_dependency=scaffolding_dep,
        persistence=persistence,
        speed_factor=speed_factor,
        fatigue_sensitivity=fatigue_sens,
        attendance_rate=attendance_rate,
        self_report_bias=self_report_bias,
        unreported_self_prob=unreported_self_prob,
        telemetry_missing_prob=telemetry_missing_prob,
        gapped_skills=gapped_skills,
        misconception_skills=misconception_skills,
        skill_offsets=skill_offsets,
        dormant_skills=dormant_skills,
    )
