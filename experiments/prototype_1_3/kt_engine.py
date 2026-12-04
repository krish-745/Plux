"""Module 3: SoftGrades KT engine. Beta grade buckets, an HMM mastery probability, and gates.

Pure functions over SkillKTState: the same state and event always give the same new state.
Change 1: cohort mean, item difficulty and conformal width come from a frozen Calibration.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable

from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration, SkillKTState, StudentProfile
from experiments.prototype_1_3.stats import beta_logpdf, beta_ppf, clip, logit, sigmoid

TAU_DEFAULT = 2.0
TAU_GRADE = 3.0
P_L_DEFAULT = 0.55
FORGET_RATE = 0.002
MIN_RETAIN = 0.90
ALPHA_FLOOR = 0.05
MASTERED = (8.0, 1.8)  # Beta likelihood of a score given mastery
UNMASTERED = (2.2, 4.2)
P_TRANSIT = 0.15
GATE_P = 0.85
GATE_N = 3
GATE_LCB = 0.70
MISS_BELOW = 0.50
MISS_RESET_AT = 0.70
DIFFICULTY_SHRINK = 20.0


def calibrate(
    observations: Iterable[tuple[str, float]], residuals: dict[str, list[float]] | None = None
) -> Calibration:
    """Seed-time calibration from (item_id, score in [0, 1]) pairs. Run once, then frozen."""
    obs = [(i, clip(y)) for i, y in observations]
    if not obs:
        return Calibration()
    cohort_mean = sum(y for _, y in obs) / len(obs) if len(obs) >= 20 else 0.75
    z_global = sum(logit(y) for _, y in obs) / len(obs)
    per_item: dict[str, list[float]] = defaultdict(list)
    for i, y in obs:
        per_item[i].append(logit(y))
    difficulty = {}
    for i, zs in sorted(per_item.items()):
        n = len(zs)
        # positive when the cohort scores high, so subtracting it discounts easy items
        difficulty[i] = round(n / (n + DIFFICULTY_SHRINK) * (sum(zs) / n - z_global), 10)
    q = dict(Calibration().conformal_q)
    for dom, errs in (residuals or {}).items():
        if errs:
            s = sorted(abs(e) for e in errs)
            q[dom] = s[min(len(s) - 1, math.ceil(0.9 * len(s)) - 1)]
    return Calibration(cohort_mean=round(cohort_mean, 10), item_difficulty=difficulty, conformal_q=q)


def _gates(s: SkillKTState, calib: Calibration) -> SkillKTState:
    a, b = s.alpha, s.beta
    s.predicted_mean = a / (a + b)
    s.lcb_25 = beta_ppf(0.25, a, b)
    q = calib.conformal_q.get(s.domain, 0.2)
    s.conformal_ci_90 = (max(0.0, s.predicted_mean - q), min(1.0, s.predicted_mean + q))
    s.routine_unlocked = s.p_mastery >= GATE_P and s.assessments_taken >= GATE_N
    if settings.ACTIVE["proof_rule"] == "trusted_fast_elo":
        s.proficiency_demonstrated = (
            len(s.proof_passed_questions) >= 2
            and s.proof_unseen_pass
            and s.proof_latest_pass
            and sigmoid(s.elo_theta) >= settings.ELO_PROVEN
        )
    elif settings.ACTIVE["proof_rule"] == "bar_elo":
        # D017 pick 1: two passes on different items, the latest not a miss, and the Elo estimate high enough
        s.proficiency_demonstrated = (
            s.assessments_taken >= GATE_N
            and len(s.passed_items) >= 2
            and s.consecutive_misses == 0
            and sigmoid(s.elo_theta) >= settings.ELO_PROVEN
        )
    elif settings.ACTIVE["proof_rule"] == "confident_elo":
        # Lab: two passes on different items, the latest not a miss, and we are sure enough the score is high.
        # A steady student gets there in fewer answers; a right-wrong-right student needs more.
        s.proficiency_demonstrated = (
            len(s.passed_items) >= settings.CONF_DISTINCT_PASSES
            and s.proof_latest_pass
            and confident_low(s) >= settings.CONF_BAR
        )
    else:
        s.proficiency_demonstrated = s.routine_unlocked and s.lcb_25 >= GATE_LCB
    return s


def confident_low(s: SkillKTState) -> float:
    """The lower edge of the band around P(right on a typical question), at CONF_Z."""
    return sigmoid(s.elo_theta - settings.CONF_Z * math.sqrt(max(s.elo_var, 0.0)))


def proof_line(s: SkillKTState) -> dict | None:
    """The evidence line for the confident_elo rule (Proof-3): why a topic is Proven, or why not yet.

    {"proven", "more", "words"}; `more` is how many more right answers on new questions, one a day, would prove it
    (None past 30). Other presets have no such line and get None, so their own wording stays."""
    if settings.ACTIVE["proof_rule"] != "confident_elo":
        return None
    passes = len(s.passed_items)
    if s.proficiency_demonstrated:
        sure = round(50 * (1 + math.erf(settings.CONF_Z / math.sqrt(2))))  # z 1.28 is a 90% one-sided band
        quarters = max(int(confident_low(s) * 4), 1)
        return {"proven": True, "more": 0,
                "words": f"Proven: right on {passes} different questions, and we're {sure}% sure you'd get at least "
                         f"{quarters} in 4 right."}
    theta, var, more = s.elo_theta, s.elo_var, None
    for k in range(1, 31):
        theta, var = confident_update(theta, var, 1.0, 0.0, 1.0)
        if (passes + k >= settings.CONF_DISTINCT_PASSES
                and sigmoid(theta - settings.CONF_Z * math.sqrt(var)) >= settings.CONF_BAR):
            more = k
            break
    if more is None:
        return {"proven": False, "more": None,
                "words": "Not proven yet: it needs a longer run of steady answers on different questions."}
    lead = "your latest answer needs to be right, and then " if s.proof_checks and not s.proof_latest_pass else ""
    return {"proven": False, "more": more,
            "words": f"Not proven yet: {lead}{more} more steady answer{'s' if more != 1 else ''} on different "
                     f"questions."}


def confident_update(theta: float, var: float, y: float, d_i: float, dt_days: float) -> tuple[float, float]:
    """One Bayesian step for a logistic score with a normal belief (the Laplace step, Glicko without its g factor).

    The uncertainty first grows with the days since the last answer, then shrinks by the answer's information
    p(1-p). The score moves by var * (y - p): big moves while we know little, small ones once we are sure.
    y is the effective result in [0, 1]."""
    var = var + settings.CONF_DRIFT_PER_DAY * max(0.0, dt_days)
    p = sigmoid(theta + d_i)
    var = 1.0 / (1.0 / var + p * (1.0 - p))
    return theta + var * (y - p), var


def finish(
    s: SkillKTState, prev: SkillKTState, y_eff: float, item_id: str | None, t_days: float, calib: Calibration,
    *, proof: AssessmentProof | None = None,
) -> SkillKTState:
    """The end of every update: the D017 trackers, the gates, then the review ladder. Shared by all belief variants.

    The trackers always run (they cost nothing and the baseline rules ignore them), so a run can switch preset
    on a stored log. The ladder runs only when the preset has one."""
    d_i = calib.item_difficulty.get(item_id, 0.0) if item_id else 0.0
    right = y_eff >= settings.PASS_AT
    miss = y_eff < MISS_BELOW
    trusted_proof = settings.ACTIVE["proof_rule"] == "trusted_fast_elo"
    confident_proof = settings.ACTIVE["proof_rule"] == "confident_elo"
    eligible = bool(proof and proof.eligible)
    if confident_proof and proof:
        # Older D019 metadata allowed low-rung hints in eligible; only strong checks certified no hint.
        eligible = eligible and (proof.strong if proof.confident_eligible is None else proof.confident_eligible)
    counts_for_proof = eligible or (confident_proof and miss)
    if trusted_proof:
        if proof and eligible:
            k = settings.ELO_K * (2 / (1 + 0.15 * prev.proof_checks) + 0.5)
            s.elo_theta += k * (y_eff - sigmoid(prev.elo_theta + d_i))
            s.proof_checks += 1
            s.proof_latest_pass = right
            if right and proof.strong:
                s.proof_unseen_pass |= proof.unseen
                if proof.question_id not in s.proof_passed_questions:
                    s.proof_passed_questions.append(proof.question_id)
                    if item_id:
                        s.passed_items.append(item_id)
    elif confident_proof:
        if counts_for_proof:
            s.elo_theta, s.elo_var = confident_update(
                prev.elo_theta, prev.elo_var, y_eff, d_i, t_days - prev.proof_timestamp_days
            )
            s.proof_timestamp_days = max(prev.proof_timestamp_days, t_days)
            s.proof_checks += 1
            if right or miss:
                s.proof_latest_pass = right
            if right and item_id and proof and proof.question_id not in s.proof_passed_questions:
                s.proof_passed_questions.append(proof.question_id)
                s.passed_items.append(item_id)
    else:
        s.elo_theta += settings.ELO_K * (y_eff - sigmoid(prev.elo_theta + d_i))
        if right and item_id and item_id not in s.passed_items:
            s.passed_items.append(item_id)
    s.run = s.run + 1 if right else 0
    s.ever_run = s.ever_run or s.run >= settings.WHEEL_SPIN_RUN
    _gates(s, calib)
    if (trusted_proof or confident_proof) and not counts_for_proof:
        return s  # practice that supplies no proof evidence cannot change its review ladder
    ladder = settings.ACTIVE["review_ladder"]
    if ladder and settings.ACTIVE["review_fail"] == "practising" and prev.proficiency_demonstrated and prev.next_review_day is not None:
        # I-502 #3: only a due review changes a proven topic. A pass climbs the ladder; a fail is back to Practising
        if t_days < prev.next_review_day:
            s.proficiency_demonstrated = True
        elif right:
            s.proficiency_demonstrated = True
            s.review_k = prev.review_k + 1
            s.next_review_day = t_days + ladder[min(s.review_k, len(ladder) - 1)]
        else:
            s.proficiency_demonstrated = False
            s.elo_theta, s.passed_items, s.run = 0.0, [], 0
            s.elo_var = settings.CONF_PRIOR_VAR
            s.review_k, s.next_review_day = 0, None
        return s
    if ladder:
        if not s.proficiency_demonstrated:
            s.review_k, s.next_review_day = 0, None
        elif not prev.proficiency_demonstrated or s.next_review_day is None:
            s.review_k, s.next_review_day = 0, t_days + ladder[0]  # first review after one day
        elif t_days >= s.next_review_day:  # a review was answered
            s.review_k = s.review_k + 1 if right else 0
            s.next_review_day = t_days + ladder[min(s.review_k, len(ladder) - 1)]
    return s


def init_skill(
    skill_id: str,
    calib: Calibration,
    profile: StudentProfile | None = None,
    course_grade: float | None = None,
    domain: str = "STEM",
) -> SkillKTState:
    """Cold-start prior. A verified course grade beats a self-declared level, which beats nothing."""
    declared = (profile.self_declared_skills if profile else {}).get(skill_id)
    if course_grade is not None:
        tau = TAU_GRADE
        m0 = 0.5 * clip(course_grade) + 0.5 * calib.cohort_mean
        p_l = clip(course_grade, 0.30, 0.80)
    elif declared is not None:
        tau, m0, p_l = TAU_DEFAULT, clip(declared), P_L_DEFAULT
    else:
        tau, m0, p_l = TAU_DEFAULT, calib.cohort_mean, P_L_DEFAULT
    s = SkillKTState(skill_id=skill_id, domain=domain, alpha=tau * m0, beta=tau * (1 - m0), p_mastery=p_l)
    return _gates(s, calib)


def update_skill(
    state: SkillKTState, y_eff: float, w: float, item_id: str | None, t_days: float, calib: Calibration,
    *, proof: AssessmentProof | None = None,
) -> SkillKTState:
    s = state.model_copy(deep=True)
    d_i = calib.item_difficulty.get(item_id, 0.0) if item_id else 0.0
    # A: an easy item (d_i > 0) counts for less
    y_adj = sigmoid(logit(clip(y_eff)) - d_i)
    # B: forgetting since the last event
    dt = max(0.0, t_days - s.last_timestamp_days)
    p_f = 1.0 - math.exp(-FORGET_RATE * dt)
    g = max(MIN_RETAIN, 1.0 - p_f)
    # C: grade buckets
    s.alpha = g * s.alpha + w * y_adj + ALPHA_FLOOR
    s.beta = g * s.beta + w * (1 - y_adj)
    # D: HMM mastery, tempered by the evidence weight, in log space
    l_prior = s.p_mastery * (1.0 - p_f)
    kappa = clip(w / 3.0, 0.25, 1.5)
    log1 = kappa * beta_logpdf(y_adj, *MASTERED)
    log0 = kappa * beta_logpdf(y_adj, *UNMASTERED)
    if l_prior <= 0:
        post = 0.0
    elif l_prior >= 1:
        post = 1.0
    else:
        post = sigmoid(math.log(l_prior) + log1 - math.log(1 - l_prior) - log0)
    s.p_mastery = post + (1.0 - post) * P_TRANSIT
    # streak of misses
    if y_eff < MISS_BELOW:
        s.consecutive_misses += 1
    elif y_eff >= MISS_RESET_AT:
        s.consecutive_misses = 0
    s.assessments_taken += 1
    s.last_y_eff = y_eff
    s.last_timestamp_days = max(s.last_timestamp_days, t_days)
    return finish(s, state, y_eff, item_id, t_days, calib, proof=proof)


def combine_grades(pairs: list[tuple[float, float]]) -> float:
    """A topic's course grades, as (grade, how much the course covers the topic) pairs, to one prior grade.
    Baseline: the best grade. Variants replace this function (kt_variants.py)."""
    return max(g for g, _ in pairs)


def project_state_at(state: SkillKTState, current_days: float, calib: Calibration) -> SkillKTState:
    """The belief on `current_days` with no new event. Baseline: time changes nothing (variants replace this)."""
    return state


def practice_nudge(state: SkillKTState, w: float) -> SkillKTState:
    """X5: a correct Board tap adds a little to the score (alpha) and nothing else. Mastery, the run, the passed items,
    the Elo score, the misses and the proof flags are untouched, so a tap can raise the score but never prove a topic
    and never lower anything. A wrong tap is not recorded at all, so it never reaches here."""
    s = state.model_copy(deep=True)
    s.alpha += w
    s.predicted_mean = s.alpha / (s.alpha + s.beta)
    s.lcb_25 = beta_ppf(0.25, s.alpha, s.beta)
    return s


def mark_completed(state: SkillKTState, t_days: float) -> SkillKTState:
    """A module finished without assessment: completed, never mastered by itself."""
    s = state.model_copy(deep=True)
    s.module_completed = True
    s.last_timestamp_days = max(s.last_timestamp_days, t_days)
    return s


def p_grade_at_least(state: SkillKTState, g: float) -> float:
    """P(grade >= g) under the skill's Beta state, for the interest-evidence divergence trigger."""
    from experiments.prototype_1_3.stats import betainc

    return 1.0 - betainc(g, state.alpha, state.beta)
