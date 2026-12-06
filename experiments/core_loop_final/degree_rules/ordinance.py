"""The institute's B.Tech ordinance, as numbers with their clause (an experiment, stream 5).

Source: the ordinance document, kept outside git. This file cites clause numbers only; the institute's name, and the
document's name, stay out of tracked files (docs/anonymity.md). Clause numbers follow the 2026-11-14 version of the
regulations (applicable to the 2015 batch onwards). An earlier copy counted credits at twice this scale and capped a
semester at 50; that copy is superseded, and nothing here comes from it.

Units. The ordinance counts credits as 1 per lecture period, 1 per tutorial period and 0.5 per laboratory hour (7.1).
Every course in the graph (CSE and AIDS, all 119 course files) has exactly that: L + T + P/2 = credits. So the ordinance's
credit numbers are on the graph's own scale and `CREDIT_SCALE` is 1. `to_graph_credits` stays as the one place a
conversion would go if the scales ever differ again.

Only what the ordinance states is here. It has no per-course CGPA cut-offs, no mutex pairs, no substitutes, no course
prerequisites and no elective slot counts; those come from the curriculum document, not from this file.
"""

from __future__ import annotations

CREDIT_SCALE = 1.0  # graph credits per ordinance credit (7.1), checked on every course


def to_graph_credits(ordinance_credits: float) -> float:
    return ordinance_credits * CREDIT_SCALE


# --- enforced by the planner and the verifier (see real_rules) ---
# 8.4(b): "normally ... not less than 16.0 credits and should not exceed 28.0"; L-T-P loading "should not exceed 32 contact hours per week"
MAX_CREDITS_PER_SEM = 28.0  # credits
MIN_CREDITS_PER_SEM = 16.0  # "normally"; reported, never enforced
MAX_CONTACT_HOURS_PER_SEM = 32  # L + T + P per week
NORMAL_DEGREE_SEMESTERS = 8  # §10.1 normal duration
MAX_DEGREE_SEMESTERS = 12  # §10.1 upper limit, including any withdrawal
# 8.4(a): all first-year courses passed before registering for third-year courses
FIRST_YEAR_LAST_SEM = 2
THIRD_YEAR_FIRST_SEM = 5
# 13.1-13.2: grade points; DD (4) is the lowest pass, F (0) means not completed (I and X are transitional, 13.3)
PASS_GRADE_POINT = 4

# 8.4(c): from semester 5, a CPI of at least 8.0 may be allowed one extra course (needs the Dean's approval)
OVERLOAD_FROM_SEM = 5
OVERLOAD_MIN_CPI = 8.0
# T033 R012: minimum CPI to be considered for minor admission.
MINOR_MIN_CPI = 7.5

# --- known, not enforced (each needs a call from the leads or data the graph lacks; see the handoff) ---
# 12.1(a): a CPI under 5.0 at the end of a semester ends the programme unless DAPC recommends and IAPC approves;
# two such semesters in a row may end it. 19.1(c): the degree needs a CPI of 5.00 or more.
MIN_CPI = 5.0
MAX_CONSECUTIVE_LOW_CPI_SEMS = 2
# How close to the line a student is warned. 12.1(a) sets the line, not a margin: 0.5 is this experiment's own choice
# and needs the leads' yes. "Within 0.5 of 5.0" is a CPI under 5.5.
WATCH_MARGIN = 0.5
# 7.2: a programme asks for 166.0 to 167.0 credits in all; the curriculum document gives the exact number per programme
TOTAL_CREDITS_RANGE = (166.0, 167.0)
# 7.4, 13.9: Extra Academic Activities in the first four semesters, graded PP or NP, outside SPI and CPI
EAA_LAST_SEM = 4
# 8.9: a course runs only with enough students: ten in an open, science or HSS elective, six in a departmental elective
MIN_REGISTRATIONS_OPEN_ELECTIVE = 10
MIN_REGISTRATIONS_DEPT_ELECTIVE = 6
# 9.1, 9.5: a summer course runs only when more than five first-year students failed it; a student may take at most
# three summer theory courses and supplementary examinations together
SUMMER_MIN_FAILED_FIRST_YEAR = 5  # "more than"
MAX_SUMMER_COURSES = 3
# Combined online IDE credits during the approved semester 7 internship must be below this threshold.
SEM7_ONLINE_CREDIT_THRESHOLD = 8
# Revised BS Economics curriculum, pp. 38–40.
ECON_ELECTIVE_MIN_COURSES = 4
ECON_ELECTIVE_TERMS = (7, 8)

# Published four-year programme credit totals (C pp. 4-56; O 7.2 cites 166-167)
PROGRAMME_TOTAL_CREDITS: dict[str, float] = {
    "che": 166.0, "chemical": 166.0, "chemical engineering": 166.0,
    "ce": 167.0, "civil": 167.0, "civil engineering": 167.0,
    "cst": 166.0, "chemical science and technology": 166.0,
    "aids": 167.0, "dsai": 167.0, "artificial intelligence and data science": 167.0,
    "cse": 167.0, "computer science and engineering": 167.0,
    "ece": 167.0, "electronics and communication engineering": 167.0,
    "eee": 166.0, "electrical and electronics engineering": 166.0,
    "econ": 167.0, "bs economics": 167.0, "economics": 167.0,
    "mnc": 168.0, "mathematics and computing": 168.0,
    "me": 166.0, "mechanical": 166.0, "mechanical engineering": 166.0,
    "mme": 166.0, "metallurgical and materials engineering": 166.0,
    "ep": 168.0, "engineering physics": 168.0,
}


def programme_total_credits(programme: str | None) -> float | None:
    if not programme:
        return None
    return PROGRAMME_TOTAL_CREDITS.get(programme.strip().lower())
# 4.1: attendance of at least 75 percent in a course, or the student is debarred from its examination
MIN_ATTENDANCE = 0.75
# 12.1(b): absent more than six weeks in a semester without sanctioned leave, the name is struck off
MAX_UNSANCTIONED_ABSENT_WEEKS = 6
# 8.5, 8.7, 13.5: an F in a compulsory course is cleared in the summer term or repeated when next offered; an F in an
# elective may be cleared the same way or replaced by another elective of the same group; on repeating, the better
# grade counts for CPI and the new grade for SPI


def real_rules() -> dict:
    """The rules the planner and the verifier enforce, in graph credits."""
    return {
        "course_overload": True,
        "max_total_credits_per_sem": to_graph_credits(MAX_CREDITS_PER_SEM),
        "max_contact_hours_per_sem": float(MAX_CONTACT_HOURS_PER_SEM),
    }


def overload_status(profile, semester: int) -> dict:
    """Section 8.4(c). Use the current transcript only for the current semester."""
    approved = profile.approved_overloads.get(semester)
    if semester < OVERLOAD_FROM_SEM:
        status = "ineligible_semester"
    elif semester == profile.current_semester and profile.cgpa_known and profile.cgpa < OVERLOAD_MIN_CPI:
        status = "ineligible_cpi"
    elif approved:
        status = "approved"
    elif semester != profile.current_semester or not profile.cgpa_known:
        status = "cpi_required"
    else:
        status = "eligible_to_apply"
    return {
        "semester": semester, "status": status, "approved_course": approved if status == "approved" else None,
        "max_extra_courses": 1, "clause": "8.4(c)",
        "apply_through": ["Faculty Advisor", "Head of Department"],
        "approval_authority": "Dean/Associate Dean (Academic)",
    }


def standing(cpi: float | None, earlier_low_semesters: int = 0) -> dict:
    """The student's standing against the CPI line of 12.1(a), as data. The plan carries it and the explanation says it.

    ok               CPI is at least the line plus the margin.
    watch            CPI is at or above 5.0 but within the margin: no rule applies yet, so this is a warning only.
    below            CPI is under 5.0. 12.1(a): the student may continue only if DAPC recommends it and IAPC approves,
                     and is warned that the CPI has to come back up to 5.0. 19.1(c): the degree needs 5.00.
    may_not_continue CPI is under 5.0 and so was the previous semester's: 12.1(a) says the student may not be allowed
                     to continue.
    unknown          the CPI was not disclosed. Nothing is said, and nothing is guessed.

    This is advice about the rule. The planner does not refuse a plan for it: the decision belongs to DAPC and IAPC.
    """
    if cpi is None:
        return {"level": "unknown"}
    out = {"cpi": round(float(cpi), 2), "line": MIN_CPI}
    if cpi < MIN_CPI:
        out["level"] = "may_not_continue" if earlier_low_semesters >= MAX_CONSECUTIVE_LOW_CPI_SEMS - 1 else "below"
    elif cpi < MIN_CPI + WATCH_MARGIN:
        out["level"] = "watch"
        out["margin"] = WATCH_MARGIN
    else:
        out["level"] = "ok"
    return out


def standing_sentence(st: dict) -> str:
    """The warning, written in code. Empty when there is nothing to say."""
    lv = st.get("level")
    if lv in (None, "ok", "unknown"):
        return ""
    cpi, line = st["cpi"], st["line"]
    if lv == "watch":
        return (
            f"Your CPI is {cpi:.2f}, close to the {line:.1f} line. Under the regulations a CPI below {line:.1f} at the end "
            "of a semester can end your place in the programme, and the degree needs 5.00 at the end."
        )
    if lv == "below":
        return (
            f"Your CPI is {cpi:.2f}, under the {line:.1f} line. You may stay only if your department's programme committee "
            "recommends it and the institute committee approves, and you are warned that it has to come back up to "
            f"{line:.1f}. The degree needs 5.00."
        )
    return (
        f"Your CPI is {cpi:.2f}, under {line:.1f} for the second semester in a row. The regulations say you may not be "
        "allowed to continue. Talk to your Faculty Advisor now."
    )
