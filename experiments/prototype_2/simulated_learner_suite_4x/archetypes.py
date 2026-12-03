"""Heterogeneous multi-level cognitive learner archetypes and trait sampling.

Designed independently from educational psychology and cognitive skill-acquisition
principles (power, exponential, S-curve breakthrough, step-plateau curves; dual-trace
working-memory activation + consolidated conceptual schema; stretched-exponential decay;
Ebbinghaus relearning savings; prerequisite transfer across L1/L2/L3; systematic
misconceptions; help-seeking and metacognitive miscalibration) with ZERO reference to
any mastery or retention engine code.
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
    """Private latent cognitive, multi-level domain, and behavioral traits."""

    learner_id: str
    split: str  # "development" | "evaluation"
    goal_id: str  # L0 career/study track ID
    archetype: str
    curve_family: str  # exponential | power | s_curve_aha | step_plateau | fragile_crammer | slow_durable | rusty_savings
    seed: int

    # L1 course-level domain aptitudes in [0, 1] across all courses in catalog
    course_aptitudes: dict[str, float]
    # L2 macro-topic correlated initial offsets
    l2_offsets: dict[str, float] = field(default_factory=dict)

    # Acquisition parameters
    learning_rate: float = 0.24          # conceptual gain rate per effective opportunity
    power_alpha: float = 0.34            # diminishing-returns exponent for power curves
    aha_threshold: float = 2.4           # insight accumulator threshold for s_curve_aha
    activation_gain: float = 0.28        # short-term procedural activation spike
    spacing_bonus: float = 1.4           # multiplier on conceptual gain across separate sessions

    # Memory / forgetting parameters (dual-trace)
    act_tau_hours: float = 14.0          # short-term working memory decay timescale (hours)
    decay_tau_days: float = 28.0         # conceptual schema retention timescale (days)
    decay_nu: float = 0.84               # stretched exponential exponent in (0.55, 1.0]
    consolidation_growth: float = 0.48   # stability expansion per spaced retrieval session

    # Behavioral & execution parameters
    slip_prob: float = 0.05              # careless mistake probability despite mastery
    guess_rusher_prob: float = 0.04      # rapid-guess probability on intimidating/impatient items
    help_seeking: float = 0.42           # propensity to ask for nudge/step hints (0..1)
    hint_transfer_eff: float = 0.84      # conceptual retention when solved with hints
    scaffolding_dependency: float = 0.07 # drop when hints are unavailable (assessments)
    persistence: float = 0.68            # willingness to retry after errors vs skip/abandon
    speed_factor: float = 1.0            # attempt duration multiplier (<1 fast, >1 deliberate)
    fatigue_sensitivity: float = 0.09    # accuracy degradation late in long sessions

    # Schedule & metacognition
    attendance_rate: float = 0.88        # probability of attending an available study window
    self_report_bias: float = 0.0        # shift on self-report scale (-1 under .. +1 over)
    unreported_self_prob: float = 0.14   # probability of null / unanswered onboarding self_report
    topic_report_noise: float = 0.09     # L2 topic self-report noise around perceived mastery
    telemetry_missing_prob: float = 0.022  # probability active_ms is unobserved (null)

    # Skill-specific anomalies
    gapped_skills: tuple[str, ...] = ()
    misconception_skills: dict[str, float] = field(default_factory=dict)
    skill_offsets: dict[str, float] = field(default_factory=dict)
    dormant_skills: dict[str, float] = field(default_factory=dict)

    def to_json(self) -> dict:
        return {
            "learner_id": self.learner_id,
            "split": self.split,
            "goal_id": self.goal_id,
            "archetype": self.archetype,
            "curve_family": self.curve_family,
            "seed": self.seed,
            "course_aptitudes": {k: round(v, 4) for k, v in sorted(self.course_aptitudes.items())},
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
            "gapped_skills_count": len(self.gapped_skills),
            "gapped_skills": list(self.gapped_skills),
            "misconception_skills": {k: round(v, 4) for k, v in sorted(self.misconception_skills.items())},
            "dormant_skills_count": len(self.dormant_skills),
        }


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _sample_course_aptitudes(
    rng: random.Random,
    course_ids: list[str],
    center: float,
    lo: float,
    hi: float,
) -> dict[str, float]:
    """Sample correlated domain aptitudes across 3 natural CS latent dimensions.

    Axes:
      - math_formal: discrete math, theory of computation, algorithms (`CSX09`, `CSX11`, `CSX06`)
      - programming_sw: C foundations, data structures, algorithms, OS (`CSX02`, `CSX03`, `CSX06`, `CSX19`)
      - hardware_sys: digital logic, computer architecture, OS (`CSX07`, `CSX16`, `CSX19`)
    """
    general = rng.gauss(0.0, 0.12)
    math_formal = rng.gauss(0.0, 0.09)
    prog_sw = rng.gauss(0.0, 0.09)
    hw_sys = rng.gauss(0.0, 0.09)

    weights = {
        "CSX02": (1.0, 0.15, 0.75, 0.10),
        "CSX03": (1.0, 0.30, 0.70, 0.00),
        "CSX06": (1.0, 0.65, 0.45, 0.00),
        "CSX07": (1.0, 0.10, 0.05, 0.85),
        "CSX09": (1.0, 0.85, 0.15, 0.00),
        "CSX11": (1.0, 0.80, 0.20, 0.00),
        "CSX16": (1.0, 0.05, 0.25, 0.80),
        "CSX19": (1.0, 0.10, 0.55, 0.55),
    }

    out: dict[str, float] = {}
    for cid in sorted(course_ids):
        wg, wm, wp, wh = weights.get(cid, (1.0, 0.33, 0.33, 0.33))
        noise = rng.gauss(0.0, 0.05)
        raw = center + wg * general + wm * math_formal + wp * prog_sw + wh * hw_sys + noise
        out[cid] = _clamp(raw, lo, hi)
    return out


def sample_learner_profile(
    learner_id: str,
    split: str,
    goal_id: str,
    archetype: str,
    skills: list[dict],
    topics_l2: list[dict],
    course_ids: list[str],
    seed: int,
) -> LearnerCognitiveProfile:
    """Sample a multi-level cognitive & behavioral profile for a given archetype."""
    rng = random.Random(seed)

    # Archetype baseline parameter centers
    apt_center, apt_lo, apt_hi = 0.32, 0.08, 0.78
    curve_family = "power"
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
    topic_report_noise = 0.09
    telemetry_missing_prob = 0.022

    if archetype == "fast_exponential":
        curve_family = "exponential"
        apt_center, apt_lo, apt_hi = 0.42, 0.22, 0.85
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
        apt_center, apt_lo, apt_hi = 0.20, 0.08, 0.52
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
        apt_center, apt_lo, apt_hi = 0.24, 0.10, 0.58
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
        apt_center, apt_lo, apt_hi = 0.38, 0.18, 0.78
        lr = rng.uniform(0.22, 0.34)
        slip_prob = rng.uniform(0.14, 0.24)
        speed_factor = rng.uniform(0.60, 0.86)
        persistence = rng.uniform(0.70, 0.90)
        fatigue_sens = rng.uniform(0.12, 0.24)

    elif archetype == "guesser_rusher":
        curve_family = "exponential"
        apt_center, apt_lo, apt_hi = 0.24, 0.08, 0.56
        lr = rng.uniform(0.14, 0.24)
        guess_rusher_prob = rng.uniform(0.36, 0.62)
        help_seeking = rng.uniform(0.04, 0.18)
        persistence = rng.uniform(0.18, 0.38)
        speed_factor = rng.uniform(0.52, 0.78)
        slip_prob = rng.uniform(0.07, 0.13)

    elif archetype == "hint_dependent_scaffolder":
        curve_family = "power"
        apt_center, apt_lo, apt_hi = 0.28, 0.12, 0.62
        lr = rng.uniform(0.18, 0.28)
        help_seeking = rng.uniform(0.72, 0.95)
        hint_transfer_eff = rng.uniform(0.62, 0.80)
        scaffolding_dep = rng.uniform(0.16, 0.28)
        persistence = rng.uniform(0.62, 0.86)
        speed_factor = rng.uniform(1.05, 1.38)

    elif archetype == "prerequisite_gapped":
        curve_family = "power"
        apt_center, apt_lo, apt_hi = 0.46, 0.28, 0.76
        lr = rng.uniform(0.22, 0.34)

    elif archetype == "misconception_prone":
        curve_family = "power"
        apt_center, apt_lo, apt_hi = 0.36, 0.18, 0.72
        lr = rng.uniform(0.20, 0.30)

    elif archetype == "rusty_returner":
        curve_family = "rusty_savings"
        apt_center, apt_lo, apt_hi = 0.20, 0.10, 0.42
        lr = rng.uniform(0.20, 0.30)
        act_gain = rng.uniform(0.30, 0.45)
        decay_tau_d = rng.uniform(22.0, 38.0)
        self_report_bias = rng.uniform(0.10, 0.35)

    elif archetype == "miscalibrated_overconfident":
        curve_family = "power"
        apt_center, apt_lo, apt_hi = 0.16, 0.06, 0.34
        lr = rng.uniform(0.14, 0.22)
        self_report_bias = rng.uniform(0.55, 0.90)
        unreported_self_prob = 0.0
        help_seeking = rng.uniform(0.08, 0.24)
        speed_factor = rng.uniform(0.65, 0.90)
        slip_prob = rng.uniform(0.06, 0.11)

    elif archetype == "miscalibrated_underconfident":
        curve_family = "exponential"
        apt_center, apt_lo, apt_hi = 0.56, 0.42, 0.86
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

    course_aptitudes = _sample_course_aptitudes(rng, course_ids, apt_center, apt_lo, apt_hi)

    # Hierarchical L2 + L3 variance across the 58 macro-topics and 160 L3 skills
    l2_offsets = {
        t["l2_id"]: _clamp(rng.gauss(0.0, 0.085), -0.18, 0.18)
        for t in topics_l2
    }
    skill_offsets = {
        s["skill_id"]: _clamp(rng.gauss(0.0, 0.095), -0.22, 0.22)
        for s in skills
    }

    gapped_skills: tuple[str, ...] = ()
    misconception_skills: dict[str, float] = {}
    dormant_skills: dict[str, float] = {}

    if archetype == "prerequisite_gapped":
        dependents_count = {s["skill_id"]: 0 for s in skills}
        for s in skills:
            for p in s["prerequisites"]:
                dependents_count[p] = dependents_count.get(p, 0) + 1
        foundational = [s["skill_id"] for s in skills if dependents_count[s["skill_id"]] >= 1]
        rng.shuffle(foundational)
        gapped_skills = tuple(sorted(foundational[: rng.randint(12, 18)]))

    if archetype == "misconception_prone":
        all_sids = [s["skill_id"] for s in skills]
        chosen = rng.sample(all_sids, k=rng.randint(12, 18))
        misconception_skills = {sid: rng.uniform(0.45, 0.75) for sid in sorted(chosen)}

    if archetype == "rusty_returner":
        # Prior exposure heavily concentrated in early courses (CSX02, CSX07, CSX09, CSX03)
        early_courses = {"CSX02", "CSX07", "CSX09", "CSX03"}
        for s in skills:
            p_dorm = 0.75 if s["course_id"] in early_courses else 0.45
            if rng.random() < p_dorm:
                dormant_skills[s["skill_id"]] = rng.uniform(0.55, 0.85)

    return LearnerCognitiveProfile(
        learner_id=learner_id,
        split=split,
        goal_id=goal_id,
        archetype=archetype,
        curve_family=curve_family,
        seed=seed,
        course_aptitudes=course_aptitudes,
        l2_offsets=l2_offsets,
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
        topic_report_noise=topic_report_noise,
        telemetry_missing_prob=telemetry_missing_prob,
        gapped_skills=gapped_skills,
        misconception_skills=misconception_skills,
        skill_offsets=skill_offsets,
        dormant_skills=dormant_skills,
    )
