"""T043 planner code constants for transcript pacing and CGPA headroom.

Published institute requirements come from the academic rules layer. The transcript
constants are centralized here, as checked by
`test_no_cgpa_or_credit_constant_outside_the_config_row`. Scores are normalized
to 0–1 (grade points / 10). See TRANSCRIPT_RULES.md for each constant's role.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TranscriptConfig:
    # per-course grade bands
    low_grade: float = 0.75  # below this, a passed course is a weak prerequisite
    high_grade: float = 0.90  # at or above this, its dependants get less time (the check stays)
    pass_grade: float = 0.4  # below this the course is a backlog
    low_boost_pct: int = 30  # extra minutes on a dependant, per low prerequisite
    high_cut_pct: int = 20  # fewer minutes on a dependant, per high prerequisite
    backlog_boost_pct: int = 50  # extra minutes on a course the student failed and now repeats
    min_factor_pct: int = 50  # a block never drops below this share of its catalogue minutes
    refresh_minutes: int = 45  # a refresh step before a dependant of a low prerequisite
    check_minutes: int = 15  # the check that stays after a high grade
    # CGPA headroom
    cgpa_scale_max: int = 10  # CGPA is out of this
    cgpa_floor: float = 5.0  # default floor; a student's own floor replaces it
    near_floor_margin: float = 1.0  # "near" means below floor + margin
    normal_load_credits: int = 8  # no term above this near the floor (institute cap is 22)
    max_electives_near_floor: int = 2  # electives a term near the floor
    minutes_per_hour: int = 60


CONFIG = TranscriptConfig()
