"""Product-lead review values for calendar-aware planner behavior."""

# PROPOSED, product lead to review
CALENDAR_RULES = {
    "day_weights": {
        "normal": 1.0,  # Product lead to confirm the normal-day baseline.
        "holiday": 0.3,  # Product lead to confirm the optional holiday offer.
        "holiday_opt_in": 1.0,  # Product lead to confirm the holiday opt-in weight.
        "exam_day": 0.6,  # Product lead to confirm a dated exam-day weight.
        "exam_window": 0.6,  # Product lead to confirm an institution-wide exam-window weight.
        "heavy_event": 0.4,  # Product lead to confirm heavy event and fest days.
        "medium_event": 0.7,  # Product lead to confirm medium event days.
        "light_event": 0.9,  # Product lead to confirm light event days.
        "midsemester_break": 1.2,  # Product lead to confirm the free-day offer.
        "vacation": 1.0,  # Product lead to confirm the vacation offer.
    },
    "exam_revision_share": 0.60,  # Product lead to confirm revision's minimum plan share.
    "fest_weekend_max_share": 0.50,  # Product lead to confirm the maximum fest-weekend share.
    "exam_ramp_days_before": 10,  # Product lead to confirm the lead-in duration.
    "exam_ramp_days_after": 3,  # Product lead to confirm the recovery duration.
    "goal_multiplier": {
        "normal": 1.0,  # Product lead to confirm normal goal time.
        "at_exam": 0.0,  # Product lead to confirm no new goal work in an exam window.
        "ramp_floor": 0.5,  # Product lead to confirm the pre-exam goal-time floor.
    },
    "degree_course_multiplier": {
        "normal": 1.0,  # Product lead to confirm normal degree-course time.
        "ramp_peak": 1.5,  # Product lead to confirm the pre-exam course-time peak.
    },
    "class_load": {
        "reference_minutes": 120,  # Product lead to confirm the reference class load.
        "minutes_per_weight_loss": 600,  # Product lead to confirm the class-load slope.
        "minimum_weight": 0.3,  # Product lead to confirm the minimum after class load.
        "days_per_week": 7,  # Calendar divisor for the weekly budget.
    },
    "new_goal_topics_in_stress": False,
    "light_days_preserve_streak": True,
}
