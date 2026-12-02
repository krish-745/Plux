"""Switches for the pipeline's decision rules, and the list of numbers nobody has measured.

Two presets. `baseline` is what the code did before 14 Nov evening and what the unit tests expect. `d017` takes
the three picks of D017 (ops/decisions/D017-engine-picks-from-t020.md) and a batched re-plan. Nothing here changes
a default: a run opts in with `use("d017")` or `--preset d017`.

Only switches live here. The assumed numbers stay where the code uses them; ASSUMED below names each one so a
report can say "assumed, not measured", and tests/test_settings.py checks the listed values still match the code.
"""

from __future__ import annotations

PRESETS: dict[str, dict] = {
    "baseline": {
        # Proven = P(mastered) >= 0.85, >= 3 assessments, 25th percentile >= 0.70 (kt_engine._gates)
        "proof_rule": "baseline",
        # T2 = 2 misses in a row, or one weak result while P(mastered) < 0.60 (triggers.struggling)
        "struggle_rule": "two_of_three",
        # No review of a proven topic
        "review_ladder": None,
        # A failed review: the proof rule re-runs on every answer, so a miss can un-prove (and one pass re-prove)
        "review_fail": "gates",
        # A review asks the next question in catalogue order
        "review_pick": "rotate",
        # Re-plan after every answer
        "replan": "answer",
    },
    "d017": {
        # D017 pick 1: two fresh passes on different items, latest not a miss, and the Elo estimate >= 0.85
        "proof_rule": "bar_elo",
        # D017 pick 2: wheel-spin, ten tries without three right in a row
        "struggle_rule": "wheel_spin",
        # D017 pick 3: the fixed ladder, in days
        "review_ladder": (1, 3, 7, 14, 30, 60, 120),
        "review_fail": "gates",
        "review_pick": "rotate",
        # Re-plan once per block (all the answers on one topic in a sitting), not per answer
        "replan": "block",
    },
    # d017 plus I-502 #3 and #4 (T020 tier 1+2, ops/insights/I-502-tier12-recommendations.md). Not yet measured on
    # this code: e5's numbers come from tech-pm's tracker, which differs in one way noted at review_fail below.
    "i502": {
        "proof_rule": "bar_elo",
        # I-502 #7 (e4): wheel-spin counted over a current course's topics together, not per topic
        "struggle_rule": "wheel_spin_course",
        "review_ladder": (1, 3, 7, 14, 30, 60, 120),
        # I-502 #3 (e5 arm B): a proven topic stays proven until a due review; a failed review sends it back to
        # Practising with its Elo at 0 and its passes cleared, so it is proven again only by the full rule. Unlike
        # e5's tracker, old questions may count again: 1,285 of 1,587 topics have fewer than 3 quick questions,
        # and with "new questions only" they could never be proven a second time.
        "review_fail": "practising",
        # I-502 #4: a review asks a quick question the student has not passed on this topic, when one exists
        "review_pick": "fresh",
        "replan": "block",
    },
}

PRESETS["d019"] = {**PRESETS["d017"], "proof_rule": "trusted_fast_elo"}
# Lab only (wbs/5.lab-flexible-proof): d017 with the proof decided by how sure the score is, not by a fixed line
PRESETS["confident"] = {**PRESETS["d017"], "proof_rule": "confident_elo"}

ACTIVE: dict = dict(PRESETS["baseline"])

ELO_K = 0.4  # the engine's own K (engine/), as in T020 A1-c
# Unsourced, pending tech lead. R-028 specifies a weak mock and uses 40% in the demo;
# T060 proposed the date boundary as an alternative. Neither threshold is a published rule.
SPRINT_TRIGGERS = ("weak_mock", "days_to_exam")
WEAK_MOCK_MAX_SCORE = 0.40
SPRINT_EXAM_WINDOW_DAYS = 10
ELO_PROVEN = 0.85  # D017 pick 1
# confident_elo: Proven when enough different questions pass, the latest answer is not a miss,
# and the lower edge of the score's confidence band clears CONF_BAR.
CONF_DISTINCT_PASSES = 2
CONF_PRIOR_VAR = 2.0  # how unsure the score starts (logit scale); big, so the first answers move it a lot
CONF_Z = 1.28  # one-sided 90% confidence (Proof-3, chosen 3 Dec)
CONF_BAR = 0.75  # Proof-3: the lower edge of P(right on a typical question) must reach this
CONF_DRIFT_PER_DAY = 0.01  # uncertainty grows back while a topic is not practised
PASS_AT = 0.70  # a result at or above this is a pass (kt_engine.MISS_RESET_AT)
WHEEL_SPIN_TRIES = 10  # Beck and Gong 2013
WHEEL_SPIN_RUN = 3
REVIEW_CAP_PER_WEEK = 8  # at most this many review checks in one week (assumed)
LLM_TIMEOUT_S = 10.0
LLM_MAX_CALLS = 25  # worst case about 4 minutes of waiting  # per run; the explanation falls back to the template after that


def use(name: str) -> dict:
    if name not in PRESETS:
        raise ValueError(f"unknown preset {name!r}; have {sorted(PRESETS)}")
    ACTIVE.clear()
    ACTIVE.update(PRESETS[name])
    return ACTIVE


# (label, module, attribute path, value, why it is a guess). tests/test_settings.py reads each value from the code.
# A class in the path is built with no arguments (kt_variants.Config's defaults).
ASSUMED: list[tuple[str, str, str, float, str]] = [
    ("academic_share", "micro", "ACADEMIC_SHARE", 0.60, "60% of the week to current courses: a product choice, not measured"),
    ("minutes per mark", "realdata", "MINUTES_PER_MARK", 1.8, "a 100-mark, 3-hour paper; no timing data"),
    ("repair share", "micro", "REPAIR_SHARE", 0.50, "repairs take at most half of their side of the week"),
    ("lesson active share", "micro", "LESSON_ACTIVE", 0.65, "lessons at least 65% active practice"),
    ("attempt penalty", "normalizer", "GAMMA_ATTEMPTS", 0.15, "per extra attempt: not fitted"),
    ("time penalty", "normalizer", "GAMMA_TIME", 0.10, "per time ratio over 1.5: not fitted"),
    ("V7 floor", "kt_variants", "Config.floor", 0.30, "the simulator's own number, so V7's error is flattering"),
    ("V7 half-life (days)", "kt_variants", "Config.half_life_days", 60.0, "the simulator's own number, so V7's error is flattering"),
    ("Elo K", "settings", "ELO_K", 0.4, "the engine's K; T020 did not fit it"),
    ("Elo proof level", "settings", "ELO_PROVEN", 0.85, "D017: picked on sim-1 and sim1b only, a leads' call"),
    ("confident prior variance", "settings", "CONF_PRIOR_VAR", 2.0, "lab: picked by hand, swept only on the lab simulator"),
    ("confident z", "settings", "CONF_Z", 1.28, "chosen 3 Dec (Proof-3), simulated only: one-sided 90% band"),
    ("confident bar", "settings", "CONF_BAR", 0.75, "chosen 3 Dec (Proof-3), simulated only"),
    ("confident drift", "settings", "CONF_DRIFT_PER_DAY", 0.01, "lab: not fitted"),
]
