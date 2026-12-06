"""Postgres inputs and verified CP-SAT course plans for Prototype 2."""

import re
from dataclasses import asdict
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from itertools import product
from typing import Literal

from pydantic import BaseModel, Field, StrictBool, model_validator

from experiments.core_loop_final.degree_rules import macro, ordinance
from experiments.core_loop_final.degree_rules.backlog import Recovery
from experiments.core_loop_final.degree_rules.graph import Goal, KnowledgeGraph
from experiments.core_loop_final.degree_rules.rules import REAL_RULES
from experiments.core_loop_final.degree_rules.schemas import (
    AcademicRecords,
    MinorChoiceGroup,
    SkillKTState,
    StudentProfile,
    elapsed_term,
)
from experiments.core_loop_final.degree_rules.verify import verify_plan
from experiments.core_loop_final.planner import calendar_plan, ide_permissions, minor_catalogue, split_allocator, store
from experiments.core_loop_final.planner.engine import utc
from experiments.core_loop_final.planner.prior import CourseGrade

ECON_TRACK_NAMES = {
    "Spec-Data-Analytics": "Data Analytics",
    "Spec-Economic-Theories": "Economic Theories",
    "Spec-Finance-Risk": "Finance & Risk Management",
}


class ApprovedWithdrawal(BaseModel):
    start_semester: int = Field(ge=1, le=ordinance.MAX_DEGREE_SEMESTERS)
    end_semester: int = Field(ge=1, le=ordinance.MAX_DEGREE_SEMESTERS)
    approved_by: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_approval(self):
        if self.end_semester < self.start_semester or not self.approved_by.strip():
            raise ValueError("a withdrawal needs an ordered semester range and a recorded approving authority")
        return self


class SemesterConstraints(BaseModel):
    """Stored under cl_p2_student_profile.constraints['semester_plan']."""

    cpi: float | None = Field(default=None, ge=0, le=10)
    spi_last: float | None = Field(default=None, ge=0, le=10)
    goal_cpi_target: float | None = Field(default=None, ge=0, le=10)
    split_preset: split_allocator.Preset = "BALANCED"
    goal_sprint_windows: list[tuple[date, date]] = Field(default_factory=list)
    registered_courses: dict[int, list[str]] = Field(default_factory=dict)
    unregistered_semesters: set[int] = Field(default_factory=set)
    approved_withdrawals: list[ApprovedWithdrawal] = Field(default_factory=list)
    consecutive_low_cpi_semesters: int = Field(default=0, ge=0)
    last_semester: int | None = Field(default=None, ge=1, le=ordinance.MAX_DEGREE_SEMESTERS)
    failed_courses: dict[str, int] = Field(default_factory=dict)
    first_failed_semesters: dict[str, int] = Field(default_factory=dict)
    passed_courses: set[str] = Field(default_factory=set)
    repeat_pass_terms: dict[str, int] = Field(default_factory=dict)
    summer_recovery: dict[int, dict[str, Literal["repeat", "supplementary_exam"]]] = Field(default_factory=dict)
    used_supplementary_attempts: set[str] = Field(default_factory=set)
    junior_batch_exams: dict[str, Literal["exam_only", "attend_classes"]] = Field(default_factory=dict)
    confirmed_summer_offerings: dict[int, set[str]] = Field(default_factory=dict)
    offered_semesters: dict[str, list[int]] = Field(default_factory=dict)
    ide_permission_confirmations: dict[int, dict[str, StrictBool]] = Field(default_factory=dict)
    approved_overloads: dict[int, str] = Field(default_factory=dict)
    approved_backlog_cap_exemptions: dict[int, set[str]] = Field(default_factory=dict)
    approved_backlog_offerings: dict[int, set[str]] = Field(default_factory=dict)
    approved_first_year_hod_exceptions: set[str] = Field(default_factory=set)
    approved_dd_improvements: set[str] = Field(default_factory=set)
    dept_elective_offerings: dict[str, Literal["confirmed", "cancelled", "tentative"]] = Field(default_factory=dict)
    approved_sem7_internship: bool = False
    sem7_internship_online_electives: dict[str, str] = Field(default_factory=dict)
    summer_internship_completed: bool = False
    project_stages: tuple[str, str] | None = None
    curriculum_version: str = "NEP-2020"
    econ_specialization_track: str | None = None
    required_graduation_credits: float | None = Field(default=None, ge=0.0)
    enforce_graduation_credits: bool = False
    academic_records: AcademicRecords = Field(default_factory=AcademicRecords)
    approved_minor_additions: dict[int, dict[str, str]] = Field(default_factory=dict)
    approved_minor_semester_exceptions: dict[int, set[str]] = Field(default_factory=dict)
    admitted_minor_id: str | None = None
    minor_academic_focus: bool | None = None
    mutex_course_pairs: list[tuple[str, str]] = Field(default_factory=list)
    rejected_courses: set[str] = Field(default_factory=set)

    @model_validator(mode="after")
    def validate_terms(self):
        withdrawal_terms = self.withdrawal_terms
        if len(withdrawal_terms) != sum(
            leave.end_semester - leave.start_semester + 1 for leave in self.approved_withdrawals
        ):
            raise ValueError("approved withdrawal periods cannot overlap")
        if withdrawal_terms.intersection(self.registered_courses):
            raise ValueError("an approved withdrawal semester cannot have a course registration")
        if self.sem7_internship_online_electives and not self.approved_sem7_internship:
            raise ValueError("online IDEs require an approved semester 7 internship")
        if any(not slot.startswith("IDE-") for slot in self.sem7_internship_online_electives.values()):
            raise ValueError("semester 7 online courses must be mapped to IDE slots")
        if any(start > end for start, end in self.goal_sprint_windows):
            raise ValueError("goal sprint start must not be after its end")
        if any(term < 1 or len(set(codes)) != len(codes)
               for term, codes in self.registered_courses.items()):
            raise ValueError("registrations need a valid semester and unique course codes")
        if any(term < 1 or term in self.registered_courses for term in self.unregistered_semesters):
            raise ValueError("an unregistered semester needs a positive term and cannot have a registration record")
        terms = [*self.failed_courses.values(), *self.first_failed_semesters.values(), *self.summer_recovery, *self.confirmed_summer_offerings, *self.approved_overloads, *self.repeat_pass_terms.values()]
        terms.extend(term for offerings in self.offered_semesters.values() for term in offerings)
        terms.extend(self.approved_minor_additions)
        terms.extend(self.approved_backlog_cap_exemptions)
        terms.extend(self.approved_backlog_offerings)
        terms.extend(self.approved_minor_semester_exceptions)
        terms.extend(self.ide_permission_confirmations)
        if any(term < 1 for term in terms):
            raise ValueError("course and approval semesters must be positive")
        if any(not minor.strip() for additions in self.approved_minor_additions.values()
               for minor in additions.values()):
            raise ValueError("each approved minor addition needs a minor ID")
        if any(term % 2 for term in self.summer_recovery):
            raise ValueError("summer recovery follows an even semester")
        if any(sum(route == "supplementary_exam" for route in courses.values()) > ordinance.MAX_SUMMER_COURSES
               for courses in self.summer_recovery.values()):
            raise ValueError("confirmed supplementary exams exceed the summer recovery limit")
        if any(code in self.used_supplementary_attempts
               for courses in self.summer_recovery.values()
               for code, route in courses.items() if route == "supplementary_exam"):
            raise ValueError("only one supplementary exam attempt is allowed per course")
        if any(term > self.failed_courses.get(code, 0) for code, term in self.first_failed_semesters.items()):
            raise ValueError("first failure must be at or before the most recent failure")
        known_failures = self.failed_courses.keys() | self.academic_records.attendance_debarred_courses
        if not self.repeat_pass_terms.keys() <= known_failures & self.passed_courses:
            raise ValueError("a repeat pass needs a recorded failure and a passed course")
        if any(term < self.failed_courses.get(code, 0) for code, term in self.repeat_pass_terms.items()):
            raise ValueError("a repeat pass cannot predate the failure")
        return self

    @property
    def withdrawal_terms(self) -> set[int]:
        return {
            term
            for leave in self.approved_withdrawals
            for term in range(leave.start_semester, leave.end_semester + 1)
        }

    @property
    def requested_final_semester(self) -> int:
        if self.last_semester is not None:
            return self.last_semester
        return max(
            self.academic_records.last_permitted_semester,
            elapsed_term(ordinance.NORMAL_DEGREE_SEMESTERS, self.withdrawal_terms),
        )

    @property
    def planning_horizon(self) -> int:
        return min(self.requested_final_semester, self.academic_records.last_permitted_semester)


def _has_theory(ltpc: str | None) -> bool:
    return bool(ltpc and any(float(part) > 0 for part in ltpc.split("-")[:2]))


def _catalogue(conn, kg, programme, constraints, goal_weights, goal_id, repeat_ids, recorded_minor_courses):
    slots = {}
    econ_tracks: dict[str, set[str]] = {}
    for slot, course in conn.execute(
        """SELECT DISTINCT slot, course_id FROM kg_programme_slots
           WHERE programme = %s ORDER BY slot, course_id""", (programme,)
    ).fetchall():
        if programme == "econ" and slot.startswith("Spec-"):
            track = ECON_TRACK_NAMES.get(slot, slot.removeprefix("Spec-").replace("-", " "))
            econ_tracks.setdefault(track, set()).add(course)
            continue
        if course in slots and slots[course] != slot:
            raise ValueError(f"{course} belongs to multiple slots in {programme}")
        slots[course] = slot
    minor_additions = recorded_minor_courses.union(*constraints.approved_minor_additions.values())
    econ_tracks = {track: codes - minor_additions for track, codes in econ_tracks.items()}
    econ_courses = set().union(*econ_tracks.values())
    online_electives = constraints.sem7_internship_online_electives
    extras = (set(constraints.approved_overloads.values()) | minor_additions | repeat_ids
              | online_electives.keys() | econ_courses | constraints.approved_dd_improvements)
    rows = conn.execute(
        """SELECT id, name, course_code, semester, course_type, credits, ltpc, summer, programmes
           FROM kg_courses
           WHERE (course_type = 'Core' AND %s = ANY(programmes)) OR id = ANY(%s)
           ORDER BY id""", (programme, sorted(set(slots) | extras))
    ).fetchall()
    own_cores = {code: sem for code, _, _, sem, kind, _, _, _, progs in rows
                 if kind == "Core" and programme in (progs or ())}
    project_codes = {"i": [], "ii": []}
    for code, name, *_ in rows:
        if code in own_cores and (match := re.fullmatch(r"project[\s-]*(i{1,2})", (name or "").strip().casefold())):
            project_codes[match[1]].append(code)
    project_stages = constraints.project_stages
    if len(project_codes["i"]) == len(project_codes["ii"]) == 1:
        project_stages = (project_codes["i"][0], project_codes["ii"][0])
    if project_stages and any(code not in own_cores for code in project_stages):
        raise ValueError("project stages must be compulsory courses in the student's programme")
    minor_data = {
        code: (title, semester, credits, hours, skills)
        for code, title, semester, credits, hours, skills in conn.execute(
            """SELECT c.course_id, c.title, c.semester, c.credits, c.contact_hours, w.skill_weights
               FROM cl_p2_minor_course c LEFT JOIN cl_p2_minor_course_goal_weight w
               ON w.course_id = c.course_id AND w.goal_id = %s
               WHERE c.course_id = ANY(%s)""", (goal_id, sorted(minor_additions))
        ).fetchall()
    }
    rows = [row for row in rows if row[0] not in minor_data]
    rows.extend((code, title or code, code, term, "Minor", credits, None, False, [])
                for code, (title, term, credits, _, _) in sorted(minor_data.items()))
    if minor_additions & own_cores.keys():
        raise ValueError("compulsory major courses cannot be approved as minor additions")
    major_slots = {code: slot for code, slot in slots.items() if code not in minor_additions}
    if set(slots.values()) - set(major_slots.values()):
        raise ValueError("a minor addition cannot consume the last option in a major elective slot")
    for code, slot in online_electives.items():
        if slot not in major_slots.values():
            raise ValueError(f"{code} maps to {slot}, which is not an IDE slot in {programme}")
        if (code in own_cores or code in minor_additions or code in econ_courses
                or (code in major_slots and major_slots[code] != slot)):
            raise ValueError(f"{code} cannot be used as an online elective in {slot}")
    if not own_cores or not slots:
        raise ValueError(f"no complete semester curriculum loaded for {programme}")
    missing = (set(slots) | extras) - {row[0] for row in rows}
    if missing:
        raise ValueError(f"courses missing from catalogue: {', '.join(sorted(missing))}")
    first_year = sorted(code for code, term in own_cores.items()
                        if term is not None and term <= ordinance.FIRST_YEAR_LAST_SEM
                        and code not in constraints.approved_first_year_hod_exceptions)
    third_year_extras = {code for term, code in constraints.approved_overloads.items()
                         if term >= ordinance.THIRD_YEAR_FIRST_SEM}
    third_year_extras.update(code for term, codes in constraints.approved_minor_additions.items()
                             if term >= ordinance.THIRD_YEAR_FIRST_SEM for code in codes)
    slot_terms = {}
    courses = []
    for code, name, course_code, term, _, credits, ltpc, summer, _ in rows:
        slot = major_slots.get(code)
        ide_slot = online_electives.get(code, slot)
        permission_denial = None
        ide_confirmed_terms = None
        if ide_slot and ide_slot.startswith("IDE-"):
            permission = ide_permissions.published_permission(programme, code, course_code)
            if permission is None:
                confirmed = {s for s, answers in constraints.ide_permission_confirmations.items() if answers.get(code)}
                confirmed.update(s for s, registered in constraints.registered_courses.items() if code in registered)
                if code in online_electives:
                    confirmed.add(elapsed_term(7, constraints.withdrawal_terms))
                ide_confirmed_terms = tuple(sorted(confirmed))
            elif not permission[1]:
                permission_denial = permission[0]
        if term is None or credits is None or (not ltpc and code not in minor_data):
            raise ValueError(f"incomplete curriculum data for {code}")
        if slot and slot_terms.setdefault(slot, term) != term:
            raise ValueError(f"options in {slot} disagree on the curriculum semester")
        if slot and code in own_cores:
            raise ValueError(f"{code} is both a compulsory course and an elective option")
        offerings = constraints.offered_semesters.get(code)
        if code in minor_data:
            allowed = {elapsed_term(term, constraints.withdrawal_terms)} | {
                exception_term for exception_term, approved_courses in constraints.approved_minor_semester_exceptions.items()
                if code in approved_courses
            }
            if offerings is None:
                offerings = sorted(allowed)
            else:
                offerings = sorted(allowed.intersection(offerings))
        hours = minor_data[code][3] if code in minor_data else (
            0.0 if summer else sum(float(part) for part in ltpc.split("-")[:3])
        )
        if code in minor_data:
            # Stored minor weights already include goal importance. Convert to coverage before
            # the solver applies goal importance and the student's mastery gap.
            teaches = {skill: weight / goal_weights[skill] for skill, weight in (minor_data[code][4] or {}).items()
                       if goal_weights.get(skill, 0) > 0}
        else:
            teaches = {skill: 1.0 for skill in kg.course_skills(code) if skill in goal_weights} if goal_weights else {}
        course_type = "Open_Elective" if slot else "Extra"
        if code in own_cores:
            course_type = "Core"
        elif code in econ_courses or (slot and slot.startswith("DE-")):
            course_type = "Dept_Elective"
        prereqs = list(first_year) if (
            term >= ordinance.THIRD_YEAR_FIRST_SEM or code in third_year_extras or code in online_electives
        ) else []
        if project_stages and code == project_stages[1]:
            prereqs.append(project_stages[0])
        courses.append(dict(
            code=code, title=name, credits=float(credits),
            semester=term if code in own_cores or slot or code in econ_courses else None,
            semester_offered="Odd" if term % 2 else "Even",
            course_type=course_type,
            elective_slot=slot,
            ide_permission_denial=permission_denial,
            ide_confirmed_terms=ide_confirmed_terms,
            weekly_workload_hrs=float(hours) if hours is not None else 0.0,
            prereqs=prereqs,
            offered_semesters=offerings,
            is_nptel=code in online_electives,
            has_theory=_has_theory(ltpc),
            teaches=teaches,
        ))
    graph = KnowledgeGraph(dict(
        programme=programme, courses=courses, econ_tracks={name: sorted(codes) for name, codes in econ_tracks.items()},
        micro=[], resources=[], milestones=[], goals=[],
    ))
    labels = {code: human_code or code for code, _, human_code, *_ in rows}
    return graph, own_cores, slot_terms, labels, minor_data, project_stages


def _ide_permission_questions(graph, profile, options, result, placements, rules):
    recovery = Recovery(profile, graph)
    unfilled = result.programme.get("not_placed", {})
    questions = []
    for code, course in sorted(graph.courses.items()):
        if course.ide_confirmed_terms is None or code in profile.completed_courses or code in options.rejected_courses:
            continue
        for term in macro.semester_offerings(course, profile, recovery, rules):
            if (term in options.registered_courses or term in course.ide_confirmed_terms
                    or code in options.ide_permission_confirmations.get(term, {})):
                continue
            if placements.get(code) == term or course.elective_slot in unfilled:
                questions.append({"course_id": code, "semester": term,
                                  "question": f"Has your department approved {course.title} as an IDE for semester {term}?"})
    return questions


def _admitted_minor_courses(conn, programme, first_term, options, minor_id, completed_major):
    """Turn a confirmed admission into approved placements in the published curriculum."""
    additions = {
        term: {code: minor for code, minor in courses.items() if minor_id is None or minor == minor_id}
        for term, courses in options.approved_minor_additions.items()
    }
    store.require_minor_course_memberships(conn, (
        (minor, code) for courses in additions.values() for code, minor in courses.items()
    ))
    if minor_id is None:
        return options, {}, {}
    requirements = conn.execute(
        """SELECT r.course_id, c.semester, r.choice_group
           FROM cl_p2_minor_requirement r JOIN cl_p2_minor_course c USING (course_id)
           WHERE r.minor_id = %s ORDER BY r.course_id""", (minor_id,)
    ).fetchall()
    required = {code: term for code, term, group in requirements if group is None}
    eligible = {code: term for code, term, _ in requirements}
    major_only = completed_major | set(options.failed_courses) | {
        code for (code,) in conn.execute(
            "SELECT id FROM kg_courses WHERE course_type = 'Core' AND %s = ANY(programmes)", (programme,)
        ).fetchall()
    }
    explicit = set().union(*additions.values())
    automatic = {}
    for code, normal_term in eligible.items():
        if code in major_only:
            continue
        terms = {elapsed_term(normal_term, options.withdrawal_terms)} | {
            term for term, codes in options.approved_minor_semester_exceptions.items() if code in codes
        }
        automatic[code] = {
            term for term in terms if first_term <= term <= options.planning_horizon and term not in options.withdrawal_terms
        }
    automatic = {code: terms for code, terms in automatic.items() if terms}

    # Keep at least one candidate for each major elective slot when admission adds overlapping courses.
    unavailable = {code: "This course is already part of your major record or requirements."
                   for code in eligible.keys() & major_only}
    for (codes,) in conn.execute(
        """SELECT array_agg(course_id) FROM kg_programme_slots
           WHERE programme = %s GROUP BY slot""", (programme,)
    ).fetchall():
        if set(codes) <= automatic.keys() | explicit:
            for code in set(codes) - explicit:
                automatic.pop(code, None)
                unavailable[code] = "This course is needed to keep your major elective slot available."
    for code, terms in automatic.items():
        for term in terms:
            additions.setdefault(term, {})[code] = minor_id
    return options.model_copy(update={"approved_minor_additions": additions}), required, unavailable


def minor_eligibility(options: SemesterConstraints, semester: int, admitted_minor_id: str | None) -> dict:
    cutoff = ordinance.MINOR_MIN_CPI
    below = options.cpi is not None and options.cpi < cutoff
    can_focus = below and semester <= ordinance.FIRST_YEAR_LAST_SEM and not admitted_minor_id
    message = None
    if options.cpi is None:
        message = "I need your CPI to check whether you meet the 7.5 minimum for a minor."
    elif below:
        message = f"Your CPI is {options.cpi:g}. You need at least {cutoff:g} to apply for a minor."
    if message and admitted_minor_id:
        message += " Your confirmed minor stays in your plan."
    focus_message = None
    if can_focus and options.minor_academic_focus is None:
        focus_message = (
            "Most minors start in semester 3. Stronger grades in semester 2 can help you work toward 7.5. "
            "Would you like more of your weekly study time to go toward your courses?"
        )
    return {
        "status": "cpi_needed" if options.cpi is None else "below_minimum" if below else "meets_minimum",
        "cpi": options.cpi, "minimum_cpi": cutoff, "message": message,
        "admitted_minor_id": admitted_minor_id,
        "academic_focus_offer": focus_message,
        "academic_focus_active": bool(can_focus and options.minor_academic_focus),
    }


def recommend_minors(conn, goal_id: str, programme: str | None, weights: dict[str, float],
                     options: SemesterConstraints) -> list[dict]:
    if not programme or not weights or options.admitted_minor_id is not None:
        return []
    skills = {
        code: {skill: value for skill, value in row.items() if skill in weights} for code, row in conn.execute(
            """SELECT course_id, skill_weights FROM cl_p2_minor_course_goal_weight
               WHERE goal_id = %s AND weight IS NOT NULL""", (goal_id,)
        ).fetchall()
    }
    ranked = []
    for minor_id, title, credits, minimum_cpi, excluded, mba_only, required, choice_groups in (
        minor_catalogue.definitions(conn)
    ):
        if programme in excluded or mba_only:
            continue
        if options.cpi is not None and options.cpi < minimum_cpi:
            continue
        groups = [sorted(set(group) - options.rejected_courses) for group in choice_groups]
        if set(required) & options.rejected_courses or any(not group for group in groups):
            continue
        best = None
        for choices in product(*groups):
            route = [*required, *choices]
            covered = {}
            for code in route:
                for skill, value in skills.get(code, {}).items():
                    covered[skill] = max(covered.get(skill, 0.0), value)
            score = sum(covered.values())
            missing = sorted(set(route) - skills.keys())
            if best is None or (score, -len(missing)) > (best["goal_score"], -len(best["unmapped_courses"])):
                best = {"minor_id": minor_id, "title": title, "minor_credits": float(credits),
                        "goal_score": score, "matched_skills": sorted(covered), "suggested_choices": list(choices),
                        "unmapped_courses": missing, "minimum_cpi": float(minimum_cpi),
                        "cpi_known": options.cpi is not None}
        if best and best["goal_score"] > 0:
            ranked.append(best)
    return sorted(ranked, key=lambda row: (-row["goal_score"], len(row["unmapped_courses"]), row["minor_id"]))[:3]


def _grade_index(entries) -> float | None:
    credits = Decimal(0)
    points = Decimal(0)
    for weight, grade in entries:
        if weight is None:
            return None
        weight = Decimal(str(weight))
        credits += weight
        points += weight * Decimal(str(grade)) * 10
    if not credits:
        return None
    return float((points / credits).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def transcripts(conn, student: str, at: datetime, programme: str | None) -> dict:
    """Return independent major and minor records as known at the requested time."""
    rows = conn.execute(
        """SELECT g.course_id, c.course_code, COALESCE(m.title, c.name),
                  CASE WHEN c.course_type = 'EAA' AND g.minor_id IS NULL THEN 0
                       ELSE COALESCE(m.credits, c.credits) END,
                  g.grade, g.completed_at, g.minor_id, g.semester, g.summer
           FROM cl_p2_course_grade g LEFT JOIN kg_courses c ON c.id = g.course_id
           LEFT JOIN cl_p2_minor_course m ON m.course_id = g.course_id AND g.minor_id IS NOT NULL
           WHERE g.student_id = %s AND g.completed_at <= %s
             AND COALESCE(g.recorded_at, g.completed_at) <= %s
           ORDER BY g.completed_at, g.course_id""",
        (student, at, at),
    ).fetchall()
    store.require_minor_course_memberships(conn, ((row[6], row[0]) for row in rows if row[6] is not None))
    major = {"programme_id": programme, "courses": [], "earned_credits": 0.0}
    minor = {"minor_id": None, "courses": [], "earned_credits": 0.0}
    for record, is_minor in ((major, False), (minor, True)):
        courses = {}
        term_grades = {}
        for code, label, title, credits, grade, completed_at, minor_id, semester, summer in rows:
            if (minor_id is not None) != is_minor:
                continue
            if is_minor:
                minor["minor_id"] = minor_id
            weight = float(credits) if credits is not None else None
            grade = round(float(grade), 6)
            course = courses.setdefault(code, {
                "course_id": code, "course_code": label or code, "title": title,
                "credits": weight, "cpi_grade": grade, "attempts": [],
            })
            course["grade"] = course["spi_grade"] = grade
            course["cpi_grade"] = max(course["cpi_grade"], grade)
            course["passed"] = course["cpi_grade"] >= ordinance.PASS_GRADE_POINT / 10
            course["completed_at"] = completed_at.isoformat()
            course["attempts"].append({
                "grade": grade, "completed_at": completed_at.isoformat(), "semester": semester, "summer": summer,
            })
            if semester is not None:
                term_grades.setdefault((semester, summer), {})[code] = (weight, grade)
        record["courses"] = sorted(courses.values(), key=lambda course: (course["completed_at"], course["course_id"]))
        earned = [course["credits"] for course in courses.values() if course["passed"]]
        record["earned_credits"] = None if None in earned else sum(earned)
        record["recorded_cpi"] = _grade_index((course["credits"], course["cpi_grade"]) for course in courses.values())
        record["recorded_spi_by_semester"] = {
            semester: _grade_index(entries.values()) for (semester, summer), entries in sorted(term_grades.items())
            if not summer
        }
        record["recorded_summer_spi"] = {
            semester: _grade_index(entries.values()) for (semester, summer), entries in sorted(term_grades.items())
            if summer
        }
    return {"major": major, "minor": minor if minor["minor_id"] is not None else None}


def semester_plan(onboarding, student: str, at: datetime, *, placements: dict[str, int] | None = None) -> dict:
    """Build and verify the remaining course schedule using facts known at at."""
    calendar_day = calendar_plan.local(at).date()
    at = utc(at)
    engine = onboarding.eng
    facts = store.facts_at(engine.conn, student, at)
    profile = facts.profile
    if not profile.programme or profile.semester is None:
        raise ValueError("save a programme and semester before generating a semester plan")
    options = SemesterConstraints.model_validate(profile.constraints.get("semester_plan", {}))
    withdrawal_terms = options.withdrawal_terms
    last_semester = options.planning_horizon
    calendar = calendar_plan.CalendarOptions.model_validate(profile.constraints.get("academic_calendar", {}))
    if options.admitted_minor_id and not engine.conn.execute(
        "SELECT 1 FROM cl_p2_minor WHERE minor_id = %s", (options.admitted_minor_id,)
    ).fetchone():
        raise ValueError("unknown admitted minor ID")
    records = transcripts(engine.conn, student, at, profile.programme)
    grades = {row["course_id"]: row["cpi_grade"] for row in records["major"]["courses"]}
    if options.approved_dd_improvements:
        if options.cpi is not None and options.cpi >= ordinance.MIN_CPI:
            raise ValueError("DD improvement requires an overall CPI below 5.00.")
        missing_grades = sorted(options.approved_dd_improvements - grades.keys())
        questions = []
        if options.cpi is None:
            questions.append("What is your current CPI?")
        if missing_grades:
            questions.append(f"What grades did you receive in {', '.join(missing_grades)}?")
        if questions:
            raise ValueError(" ".join(questions) + " Add these details before generating a DD improvement plan.")
        non_dd = sorted(code for code in options.approved_dd_improvements
                        if grades[code] != ordinance.PASS_GRADE_POINT / 10)
        if non_dd:
            raise ValueError(f"DD improvement requires a recorded DD grade for {', '.join(non_dd)}.")
    minor_record = records["minor"]
    recorded_minor_id = minor_record["minor_id"] if minor_record else None
    if recorded_minor_id and options.admitted_minor_id and recorded_minor_id != options.admitted_minor_id:
        raise ValueError("the admitted minor differs from the student's minor transcript")
    active_minor_id = recorded_minor_id or options.admitted_minor_id
    recorded_minor_courses = {row["course_id"] for row in minor_record["courses"]} if minor_record else set()
    goal_maps = onboarding.skill_maps(student, at)
    goal_map = goal_maps[0] if goal_maps else None
    entries = goal_map.entries if goal_map else ()
    goal_weights = {entry.skill_id: entry.weight for entry in entries}
    remaining_weights = {entry.skill_id: entry.weight for entry in entries if entry.group in ("ready", "locked")}
    # Cautious mastery already accounts for uncertainty and recall in the skill model.
    # Blend it with mean mastery so a high but uncertain estimate leaves room for learning.
    weights = {
        entry.skill_id: entry.weight * (1.0 - (entry.view.mastery + entry.view.cautious) / 2.0)
        for entry in entries
    }
    goal_id = goal_map.goal_id if goal_map else "degree"
    goal = Goal(goal_id, goal_map.goal_name if goal_map else "Degree", dict.fromkeys(weights, 1.0), weights, [])
    states = {skill: SkillKTState(skill_id=skill, alpha=1, beta=1, p_mastery=0.5) for skill in weights}

    if profile.semester > last_semester + 1:
        raise ValueError("current semester is beyond the planning horizon")
    failed = options.failed_courses
    if any(term >= profile.semester for term in failed.values()):
        raise ValueError("failed semester must precede the semester being planned")
    debarred = options.academic_records.attendance_debarred_courses
    options, minor_required, minor_unavailable = _admitted_minor_courses(
        engine.conn, profile.programme, profile.semester, options, active_minor_id,
        grades.keys() | options.passed_courses,
    )
    graph, cores, slot_terms, labels, minor_data, project_stages = _catalogue(
        engine.conn, engine.kg, profile.programme, options, goal_weights, goal_id, set(failed) | debarred,
        recorded_minor_courses,
    )
    requested_track = options.econ_specialization_track
    track = None
    if requested_track:
        track_id = requested_track.strip()
        track_name = ECON_TRACK_NAMES.get(track_id, track_id).casefold()
        track = next((name for name in graph.econ_tracks if name.casefold() == track_name), None)
        if track is None:
            raise ValueError(f"unknown Economics specialization {requested_track!r}; choose from {sorted(graph.econ_tracks)}")
    for codes in options.registered_courses.values():
        unknown_registration = set(codes) - graph.courses.keys()
        if unknown_registration:
            raise ValueError(f"unknown registered courses: {sorted(unknown_registration)}")
    minimum_pass = ordinance.PASS_GRADE_POINT / 10
    completed = {code: grade for code, grade in grades.items() if round(grade, 6) >= minimum_pass}
    completed.update({code: completed.get(code, minimum_pass) for code in options.passed_courses})
    for code in failed.keys() - options.passed_courses:
        completed.pop(code, None)
    first_year_holds = [
        (options.first_failed_semesters.get(code, term), options.repeat_pass_terms.get(code, profile.semester))
        for code, term in failed.items()
        if 0 < cores.get(code, ordinance.FIRST_YEAR_LAST_SEM + 1) <= ordinance.FIRST_YEAR_LAST_SEM
        and (code not in completed or code in options.repeat_pass_terms)
    ]
    first_year_holds.extend(
        (elapsed_term(cores[code], withdrawal_terms), options.repeat_pass_terms.get(code, profile.semester))
        for code in debarred - failed.keys()
        if code in cores and cores[code] in range(1, ordinance.FIRST_YEAR_LAST_SEM + 1)
        and (code not in completed or code in options.repeat_pass_terms)
    )
    unverified_first_year = {
        code for code, term in cores.items()
        if term <= ordinance.FIRST_YEAR_LAST_SEM and elapsed_term(term, withdrawal_terms) < profile.semester
        and code not in completed and code not in failed and code not in debarred
    }
    assumed = {code for code, term in cores.items()
               if term > ordinance.FIRST_YEAR_LAST_SEM and elapsed_term(term, withdrawal_terms) < profile.semester
               and code not in grades and code not in recorded_minor_courses
               and code not in profile.not_passed and code not in failed and code not in completed and code not in debarred
               and not (term >= ordinance.THIRD_YEAR_FIRST_SEM
                        and ((unverified_first_year - options.approved_first_year_hod_exceptions)
                         or any(failure < elapsed_term(term, withdrawal_terms) <= cleared
                                for failure, cleared in first_year_holds)))}
    if project_stages:
        stage_one, stage_two = project_stages
        assumed.discard(stage_one)
        if (stage_one not in completed
                or options.repeat_pass_terms.get(stage_one, 0) >= elapsed_term(cores[stage_two], withdrawal_terms)):
            assumed.discard(stage_two)
    completed.update(dict.fromkeys(assumed, minimum_pass))
    unknown = (set(profile.not_passed) | (grades.keys() - completed.keys())) - completed.keys() - failed.keys() - debarred
    open_backlogs = (failed.keys() | debarred) - completed.keys()
    first_year_backlogs = sum(0 < (cores.get(code) or 13) <= ordinance.FIRST_YEAR_LAST_SEM for code in open_backlogs)
    policy = split_allocator.advising_policy(
        options.cpi, options.goal_cpi_target, profile.semester, len(open_backlogs), first_year_backlogs,
    )
    elective_ids = {code for code, course in graph.courses.items() if course.elective_slot}
    course_pairs = [
        (a, b) for a, b in options.mutex_course_pairs
        if a != b and {a, b} <= (cores.keys() | elective_ids) and {a, b} & elective_ids
    ]
    considered_minors = ([active_minor_id] if active_minor_id else
                         sorted({minor for term in options.approved_minor_additions.values() for minor in term.values()}))
    minor_choices = {
        f"{minor}_semester_{term}": MinorChoiceGroup(minor_id=minor, courses=tuple(courses))
        for minor, term, courses in engine.conn.execute(
            """SELECT r.minor_id, min(c.semester), array_agg(c.course_id ORDER BY c.course_id)
               FROM cl_p2_minor_requirement r JOIN cl_p2_minor_course c USING (course_id)
               WHERE r.minor_id = ANY(%s) AND r.choice_group IS NOT NULL
               GROUP BY r.minor_id, r.choice_group ORDER BY r.minor_id, r.choice_group""", (considered_minors,)
        ).fetchall()
    }
    planning_profile = StudentProfile(
        student_id=student, programme=profile.programme, year=profile.year or (profile.semester + 1) // 2,
        cgpa=options.cpi or 0.0, cgpa_known=options.cpi is not None,
        consecutive_low_cpi_semesters=options.consecutive_low_cpi_semesters,
        approved_overloads=options.approved_overloads, failed_courses=failed, summer_recovery=options.summer_recovery,
        used_supplementary_attempts=options.used_supplementary_attempts,
        junior_batch_exams=options.junior_batch_exams,
        confirmed_summer_offerings=options.confirmed_summer_offerings,
        approved_backlog_cap_exemptions=options.approved_backlog_cap_exemptions,
        approved_backlog_offerings=options.approved_backlog_offerings,
        approved_first_year_hod_exceptions=options.approved_first_year_hod_exceptions,
        unverified_first_year_courses=unverified_first_year,
        approved_dd_improvements=options.approved_dd_improvements,
        dept_elective_offerings=options.dept_elective_offerings,
        approved_sem7_internship=options.approved_sem7_internship,
        sem7_internship_online_electives=options.sem7_internship_online_electives,
        summer_internship_completed=options.summer_internship_completed,
        project_stages=project_stages,
        curriculum_version=options.curriculum_version,
        econ_specialization_track=track,
        required_graduation_credits=options.required_graduation_credits,
        enforce_graduation_credits=options.enforce_graduation_credits,
        academic_records=options.academic_records,
        approved_minor_additions=options.approved_minor_additions,
        recorded_minor_id=active_minor_id,
        completed_minor_courses={row["course_id"] for row in minor_record["courses"] if row["passed"]}
        if minor_record else set(),
        minor_choice_groups={
            **minor_choices,
            **{f"required_{code}": MinorChoiceGroup(minor_id=active_minor_id, courses=(code,))
               for code in minor_required},
        },
        goal_id=goal_id, completed_courses=completed, weekly_hours_available=profile.hours_per_week or 0,
        mutex_course_pairs=course_pairs, locked_out_nodes=options.rejected_courses,
        current_semester=profile.semester, last_semester=last_semester,
        withdrawal_terms=withdrawal_terms,
    )
    rules = {
        **REAL_RULES, "keep_curriculum_terms": True, "planned_load_only": True, "prefer_programme": True,
    }
    recovery = Recovery(planning_profile, graph)
    registration_holds = recovery.first_year_clearance_holds | {
        code for code in recovery.pending - options.approved_first_year_hod_exceptions
        if code in cores and cores[code] <= ordinance.FIRST_YEAR_LAST_SEM
    }
    if recovery.first_year_clearance_holds and planning_profile.enforce_graduation_credits:
        # A clearance hold requires a partial plan. Keep reporting the degree credit requirement.
        planning_profile = planning_profile.model_copy(update={"enforce_graduation_credits": False})
    blocked_registrations = {
        code: term for term, codes in options.registered_courses.items() if term >= profile.semester
        for code in codes if registration_holds
        and (graph.courses[code].semester or term) >= ordinance.THIRD_YEAR_FIRST_SEM
    }
    eligible_registrations = {term: [code for code in codes if term < profile.semester
                                    or code not in blocked_registrations]
                              for term, codes in options.registered_courses.items()}
    confirmed = {code: term for term, codes in eligible_registrations.items() if term >= profile.semester
                 for code in codes if code not in completed or code in recovery.dd_improvements}
    current = profile.semester
    locked_courses = None
    registration_status = "unconfirmed"
    if current in withdrawal_terms:
        registration_status = "approved_withdrawal"
    elif current in options.unregistered_semesters:
        registration_status = "unregistered"
    elif current in options.registered_courses:
        registration_status = "registered"
        locked_courses = {code for code, term in confirmed.items() if term == current}
    else:
        # Until registration is clarified, use the curriculum and academic facts for the current draft.
        baseline_profile = planning_profile.model_copy(update={"mutex_course_pairs": [], "locked_out_nodes": set()})
        baseline_requests = [macro.Request(code, term) for code, term in sorted(confirmed.items())]
        baseline_goal = Goal("degree", "Degree", {}, {}, [])
        baseline = macro.solve_macro(baseline_profile, baseline_goal, graph, {}, baseline_requests, rules)
        locked_courses = set(baseline.semesters.get(current, ()))
    if locked_courses is not None:
        rules["locked_current_courses"] = locked_courses
        planning_profile = planning_profile.model_copy(update={
            "locked_out_nodes": planning_profile.locked_out_nodes - locked_courses,
        })
    requests = [macro.Request(code, term) for code, term in sorted({**(placements or {}), **confirmed}.items())]
    result = macro.solve_macro(planning_profile, goal, graph, states, requests, rules)
    plan = asdict(result)
    plan["current_registration"] = {"semester": current, "status": registration_status}
    if recovery.first_year_clearance_holds or blocked_registrations:
        plan["first_year_clearance"] = {
            "outstanding_first_year_courses": sorted(registration_holds),
            "registered_courses_to_review": blocked_registrations,
            "message": "Third-year courses are on hold until your first-year passes are confirmed. "
                       "Provide your results, clear any failed courses, or contact your Faculty Advisor and HoD "
                       "for approval to register.",
        }
    plan["ide_permission_questions"] = _ide_permission_questions(
        graph, planning_profile, options, result, placements or {}, rules,
    )
    plan["self_paced"] = [skill for skill in result.self_paced if skill in remaining_weights]
    plan["standing"] = ordinance.standing(options.cpi, options.consecutive_low_cpi_semesters)
    plan["advising_policy"] = policy
    registration_conflicts = {
        code: term for code, term in confirmed.items() if code not in result.semesters.get(term, ())
    }
    if registration_conflicts:
        raise ValueError(f"registered courses conflict with the verified semester plan: {registration_conflicts}")
    if locked_courses is not None and set(result.semesters.get(current, ())) != locked_courses:
        raise RuntimeError("semester plan changed the locked current-semester course list")
    recovery_report = result.programme.get("backlog_recovery", {})
    verified_recovery: dict[int, dict[str, Literal["repeat", "supplementary_exam"]]] = {}
    for code, term in recovery_report.get("summer", {}).items():
        verified_recovery.setdefault(term, {})[code] = "repeat"
    for code, term in recovery_report.get("supplementary", {}).items():
        verified_recovery.setdefault(term, {})[code] = "supplementary_exam"
    snapshot = calendar_plan.term_snapshot(
        calendar_day, profile.semester, calendar, result.semesters, eligible_registrations, verified_recovery,
    )
    plan["calendar_snapshot"] = snapshot.to_json()
    plan["academic_year"] = calendar_plan.academic_year(snapshot, calendar, calendar_day)
    goal_skills = engine.kg.goal_needs(goal_id) if goal_map else {}
    year_courses = {code for term in plan["academic_year"]["terms"].values() for code in term["course_ids"]}
    course_goal_value = {}
    for code in sorted(year_courses):
        course_skills = (
            {skill for skill, weight in (minor_data[code][4] or {}).items() if weight}
            if code in minor_data
            else engine.kg.course_skills(code)
        )
        shared = sorted(goal_skills.keys() & set(course_skills))
        course_goal_value[code] = {"feeds_goal": bool(shared), "skill_ids": shared}
    plan["academic_year"]["course_goal_value"] = course_goal_value
    dropped_pairs = [pair for pair in course_pairs
                     if macro.course_pair_group(pair, preference=True) in result.dropped_requests]
    verified_profile = planning_profile.model_copy(update={
        "mutex_course_pairs": [pair for pair in course_pairs if pair not in dropped_pairs],
    })
    violations = verify_plan(plan, verified_profile, graph, states, rules)
    if violations:
        raise RuntimeError("semester plan failed verification: " + "; ".join(violations))
    programme = plan["programme"]
    if unknown:
        gaps = programme.setdefault("not_placed", {})
        gaps.update({code: "failure semester needed to schedule recovery" for code in sorted(unknown)})
    plan["unmet_course_pair_preferences"] = [
        {"courses": pair, "semester": term,
         "message": "These courses must be taken together in this plan to meet programme requirements."}
        for pair in dropped_pairs
        for term, courses in result.semesters.items() if set(pair) <= set(courses)
    ]
    plan["ignored_course_pairs"] = [pair for pair in options.mutex_course_pairs if pair not in course_pairs]
    plan["programme_id"] = profile.programme
    plan["assumed_passes"] = sorted(assumed)
    plan["slot_semesters"] = {slot: elapsed_term(term, withdrawal_terms) for slot, term in slot_terms.items()}
    extension_needed = (
        options.requested_final_semester > last_semester and last_semester < ordinance.MAX_DEGREE_SEMESTERS
    )
    plan["degree_duration"] = {
        "planned_final_semester": last_semester,
        "approved_through": options.academic_records.degree_extension_approved_through,
        "extension_needs_confirmation": extension_needed,
    }
    if withdrawal_terms:
        plan["temporary_withdrawal"] = {
            "semesters": sorted(withdrawal_terms),
            "planned_final_semester": last_semester,
            "extension_needs_confirmation": extension_needed,
        }
    plan["course_codes"] = labels
    plan["transcripts"] = records
    plan["admitted_minor_id"] = active_minor_id
    plan["minor_eligibility"] = minor_eligibility(options, profile.semester, active_minor_id)
    plan["minor_recommendations"] = (
        [] if recorded_minor_id else recommend_minors(engine.conn, goal_id, profile.programme, remaining_weights, options)
    )
    plan["major_semesters"] = {}
    plan["minor_semesters"] = {}
    plan["minor_semester_conflicts"] = [
        {"course_id": code, "requested_semester": term, "normal_semester": minor_data[code][1]}
        for term, additions in sorted(options.approved_minor_additions.items())
        for code in sorted(additions)
        if profile.semester <= term <= last_semester
        and code in minor_data and term != minor_data[code][1]
        and code not in options.approved_minor_semester_exceptions.get(term, ())
    ]
    plan["load"] = {}
    for term, codes in result.semesters.items():
        approved_minor = options.approved_minor_additions.get(term, {})
        major_codes = [code for code in codes if code not in approved_minor or code in failed]
        minor_codes = [code for code in codes if code in approved_minor and code not in failed]
        plan["major_semesters"][term] = major_codes
        plan["minor_semesters"][term] = minor_codes
        unknown_hours = [code for code in minor_codes if code in minor_data and minor_data[code][3] is None]
        credits = sum(graph.courses[code].credits for code in codes)
        plan["load"][term] = {
            "credits": credits,
            "weekly_contact_hours": None if unknown_hours else sum(graph.courses[code].weekly_workload_hrs for code in codes),
            "major_credits": sum(graph.courses[code].credits for code in major_codes),
            "minor_credits": sum(graph.courses[code].credits for code in minor_codes),
            "major_weekly_contact_hours": sum(graph.courses[code].weekly_workload_hrs for code in major_codes),
            "minor_weekly_contact_hours": None if unknown_hours else sum(graph.courses[code].weekly_workload_hrs for code in minor_codes),
            "minor_courses_with_unknown_contact_hours": unknown_hours,
        }
        approved_overload = options.approved_overloads.get(term)
        normal_credits = sum(
            graph.courses[code].credits for code in major_codes
            if code != approved_overload and code not in recovery.dd_improvements
        )
        if major_codes and normal_credits < ordinance.MIN_CREDITS_PER_SEM:
            plan["load"][term]["warning"] = (
                f"Normal registration load is {normal_credits:g} credits, below the normal "
                f"{ordinance.MIN_CREDITS_PER_SEM:g}-credit minimum."
            )
    plan["minor_choices"] = {}
    for name, choice in minor_choices.items():
        completed_choices = planning_profile.completed_minor_courses.intersection(choice.courses)
        scheduled_choices = {
            code for term, courses in plan["minor_semesters"].items() for code in courses
            if code in choice.courses and options.approved_minor_additions[term][code] == choice.minor_id
        }
        selected = sorted(completed_choices or scheduled_choices)
        choice_report = {"options": list(choice.courses), "selected": selected,
                         "status": "completed" if completed_choices else "planned" if selected else "unfilled"}
        if not selected:
            choice_report["message"] = (
                "This minor requirement cannot be filled. No approved option fits your schedule "
                "and course preferences."
            )
        plan["minor_choices"][name] = choice_report
    scheduled_minor = {code: term for term, courses in plan["minor_semesters"].items() for code in courses}
    plan["minor_required_courses"] = {}
    for code, normal_term in minor_required.items():
        report = {"normal_semester": normal_term}
        if code in planning_profile.completed_minor_courses:
            report["status"] = "completed"
        elif code in scheduled_minor:
            report.update(status="planned", semester=scheduled_minor[code])
        else:
            report.update(status="unfilled", message=minor_unavailable.get(code)
                          or ("You rejected this compulsory minor course." if code in options.rejected_courses else
                              "This compulsory course could not be placed in its normal or an approved semester."))
        plan["minor_required_courses"][code] = report
    plan["overload"] = {term: ordinance.overload_status(planning_profile, term) for term in result.semesters}
    if plan["status"] == "OK" and (
        recovery.first_year_clearance_holds or blocked_registrations
        or any(programme.get(key) for key in ("not_placed", "backlog_cores", "missed_slots"))
        or any(choice["status"] == "unfilled" for choice in plan["minor_choices"].values())
        or any(course["status"] == "unfilled" for course in plan["minor_required_courses"].values())
    ):
        plan["status"] = "INCOMPLETE"
    return plan


def record_repeat_result(onboarding, student: str, at: datetime, *, course: str, term: int,
                         route: Literal["summer", "regular"], passed: bool, next_semester: int,
                         grade: float | None = None) -> dict:
    """Apply a recorded repeat outcome and return the next verified plan in one transaction."""
    at = utc(at)
    conn = onboarding.eng.conn
    if route not in ("summer", "regular") or not 1 <= term < next_semester:
        raise ValueError("provide the repeat term and a later planning semester")
    if grade is not None and (not 0 <= grade <= 1 or passed != (grade >= ordinance.PASS_GRADE_POINT / 10)):
        raise ValueError("repeat grade must be between 0 and 1 and agree with the pass result")
    with conn.transaction():
        conn.execute("SELECT student_id FROM cl_p2_student WHERE student_id = %s FOR UPDATE", (student,))
        latest = conn.execute("SELECT max(recorded_at) FROM cl_p2_student_profile WHERE student_id = %s",
                              (student,)).fetchone()[0]
        if latest is not None and at < latest:
            raise ValueError("repeat result predates the latest student profile")
        profile = store.profile_at(conn, student, at)
        options = SemesterConstraints.model_validate(profile.constraints.get("semester_plan", {}))
        failure = options.failed_courses.get(course)
        row = conn.execute("SELECT semester, ltpc FROM kg_courses WHERE id = %s", (course,)).fetchone()
        normal_semester, ltpc = row or (None, None)
        repeat_after = failure
        if repeat_after is None and normal_semester is not None and (
            course in options.academic_records.attendance_debarred_courses
        ):
            repeat_after = elapsed_term(normal_semester, options.withdrawal_terms)
        first_year_course = (normal_semester or 0) in range(1, ordinance.FIRST_YEAR_LAST_SEM + 1)
        if route == "summer":
            approved = _has_theory(ltpc) and options.summer_recovery.get(term, {}).get(course) == "repeat"
            timing_ok = repeat_after is not None and term >= repeat_after
        else:
            approved = not first_year_course or course in options.approved_backlog_offerings.get(term, ())
            timing_ok = repeat_after is not None and term > repeat_after and term not in options.withdrawal_terms
        if not (approved and timing_ok and term <= options.planning_horizon) or course in options.passed_courses:
            raise ValueError(f"{course} has no recorded {route} repeat for semester {term}")
        if profile.semester is None or next_semester < profile.semester:
            raise ValueError("cannot move the current semester backwards")
        not_passed = set(profile.not_passed)
        if failure is not None:
            options.first_failed_semesters.setdefault(course, failure)
        if passed:
            options.passed_courses.add(course)
            options.repeat_pass_terms[course] = term
            not_passed.discard(course)
        else:
            if route == "regular":
                options.failed_courses[course] = term
            not_passed.add(course)
        if route == "summer":
            options.summer_recovery[term].pop(course)
        if grade is not None:
            store.set_grades(conn, student, [
                CourseGrade(course, grade, at, semester=term, summer=route == "summer"),
            ], recorded_at=at)
        constraints = {**profile.constraints, "semester_plan": options.model_dump(mode="json")}
        store.set_profile(conn, student, at, semester=next_semester, year=(next_semester + 1) // 2,
                          not_passed=sorted(not_passed), constraints=constraints)
        return semester_plan(onboarding, student, at)
