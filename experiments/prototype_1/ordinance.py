"""The institute's B.Tech ordinance, as numbers with their clause (an experiment, stream 5).

Source: the ordinance PDF, kept outside git. This file cites clause numbers only; the institute's name, and the
PDF's name, stay out of tracked files (docs/anonymity.md).

Units. The ordinance counts credits as 2 per lecture period, 2 per tutorial period and 1 per lab hour (7.1). Every
course in the graph (CSE and AIDS, all 119 course files) carries exactly half of that: 2L + 2T + P = 2 x credits. So the
ordinance's credit numbers are on twice the graph's scale, and `to_graph_credits` is the one place that converts. A raw 50
would never bind on a graph where the busiest core semester is 23.5.

Only what the ordinance states is here. It has no per-course CGPA cut-offs, no mutex pairs, no substitutes, no course
prerequisites and no elective slot counts; those come from the curriculum document, not from this file.
"""

from __future__ import annotations

CREDIT_SCALE = 0.5  # graph credits per ordinance credit, checked on every course (see above)


def to_graph_credits(ordinance_credits: float) -> float:
    return ordinance_credits * CREDIT_SCALE


# 8.4(b): "normally ... not less than 30 credits and should not exceed 50"; L-T-P loading "should not exceed 32 contact hours"
MAX_CREDITS_PER_SEM = 50  # ordinance credits
MIN_CREDITS_PER_SEM = 30  # "normally"; reported, never enforced
MAX_CONTACT_HOURS_PER_SEM = 32  # L + T + P per week
# 8.4(a): all first-year courses passed before registering for third-year courses
FIRST_YEAR_LAST_SEM = 2
THIRD_YEAR_FIRST_SEM = 5
# 13.1-13.2, 19.1: grade points; DD (4) is the lowest pass, F (0) means not completed
PASS_GRADE_POINT = 4
# 12.1, 19.1: a CPI under 5.0 ends the programme (discretionary), and the degree needs 5.0
MIN_CPI = 5.0
# 8.4(c): from semester 5, CPI of at least 8.0 may be allowed one extra course (needs approval; not enforced)
OVERLOAD_FROM_SEM = 5
OVERLOAD_MIN_CPI = 8.0
# 10.1: eight semesters normally, twelve at most
NORMAL_SEMESTERS = 8
MAX_SEMESTERS = 12
# 7.3: six lecture-based and four lab courses per semester, a seventh lecture course with approval (needs the
# lecture/lab call for L-T-P-mixed courses; not enforced)
MAX_LECTURE_COURSES = 6
MAX_LAB_COURSES = 4


def real_rules() -> dict:
    """The rules the planner and the verifier enforce, in graph credits."""
    return {
        "max_total_credits_per_sem": to_graph_credits(MAX_CREDITS_PER_SEM),
        "max_contact_hours_per_sem": float(MAX_CONTACT_HOURS_PER_SEM),
    }
