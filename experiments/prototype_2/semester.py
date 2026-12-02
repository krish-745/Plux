"""Postgres inputs and verified CP-SAT course plans for Prototype 2."""

from dataclasses import asdict
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from experiments.prototype_1 import macro, ordinance
from experiments.prototype_1.graph import Goal, KnowledgeGraph
from experiments.prototype_1.rules import REAL_RULES
from experiments.prototype_1.schemas import SkillKTState, StudentProfile
from experiments.prototype_1.verify import verify_plan
from experiments.prototype_2 import store
from experiments.prototype_2.engine import utc


class SemesterConstraints(BaseModel):
    """Stored under p2_student_profile.constraints['semester_plan']."""

    cpi: float | None = Field(default=None, ge=0, le=10)
    consecutive_low_cpi_semesters: int = Field(default=0, ge=0)
    last_semester: int = Field(default=8, ge=1, le=12)
    failed_courses: dict[str, int] = Field(default_factory=dict)
    first_failed_semesters: dict[str, int] = Field(default_factory=dict)
    passed_courses: set[str] = Field(default_factory=set)
    repeat_pass_terms: dict[str, int] = Field(default_factory=dict)
    summer_recovery: dict[int, dict[str, Literal["repeat", "supplementary_exam"]]] = Field(default_factory=dict)
    offered_semesters: dict[str, list[int]] = Field(default_factory=dict)
    approved_overloads: dict[int, str] = Field(default_factory=dict)
    next_sem_credit_headroom: float | None = Field(default=None, ge=0, multiple_of=0.1)
    mutex_course_pairs: list[tuple[str, str]] = Field(default_factory=list)
    rejected_courses: set[str] = Field(default_factory=set)

    @model_validator(mode="after")
    def validate_terms(self):
        terms = [*self.failed_courses.values(), *self.first_failed_semesters.values(), *self.summer_recovery, *self.approved_overloads, *self.repeat_pass_terms.values()]
        terms.extend(term for offerings in self.offered_semesters.values() for term in offerings)
        if any(not 1 <= term <= 12 for term in terms):
            raise ValueError("course and approval semesters must be between 1 and 12")
        if any(term % 2 for term in self.summer_recovery):
            raise ValueError("summer recovery follows an even semester")
        if any(term > self.failed_courses.get(code, 0) for code, term in self.first_failed_semesters.items()):
            raise ValueError("first failure must be at or before the most recent failure")
        if not self.repeat_pass_terms.keys() <= self.failed_courses.keys() & self.passed_courses:
            raise ValueError("a repeat pass needs a recorded failure and a passed course")
        if any(term < self.failed_courses[code] for code, term in self.repeat_pass_terms.items()):
            raise ValueError("a repeat pass cannot predate the failure")
        return self


def _catalogue(conn, kg, programme, constraints, targets, repeat_ids):
    slots = {}
    for slot, course in conn.execute(
        """SELECT DISTINCT slot, course_id FROM kg_programme_slots
           WHERE programme = %s ORDER BY slot, course_id""", (programme,)
    ).fetchall():
        if course in slots and slots[course] != slot:
            raise ValueError(f"{course} belongs to multiple slots in {programme}")
        slots[course] = slot
    extras = set(constraints.approved_overloads.values()) | repeat_ids
    rows = conn.execute(
        """SELECT id, name, course_code, semester, course_type, credits, ltpc, summer, programmes
           FROM kg_courses
           WHERE (course_type = 'Core' AND %s = ANY(programmes)) OR id = ANY(%s)
           ORDER BY id""", (programme, sorted(set(slots) | extras))
    ).fetchall()
    own_cores = {code: sem for code, _, _, sem, kind, _, _, _, progs in rows
                 if kind == "Core" and programme in (progs or ())}
    if not own_cores or not slots:
        raise ValueError(f"no complete semester curriculum loaded for {programme}")
    missing = (set(slots) | extras) - {row[0] for row in rows}
    if missing:
        raise ValueError(f"courses missing from catalogue: {', '.join(sorted(missing))}")
    first_year = sorted(code for code, term in own_cores.items()
                        if term is not None and term <= ordinance.FIRST_YEAR_LAST_SEM)
    third_year_extras = {code for term, code in constraints.approved_overloads.items()
                         if term >= ordinance.THIRD_YEAR_FIRST_SEM}
    slot_terms = {}
    courses = []
    for code, name, _, term, _, credits, ltpc, summer, _ in rows:
        slot = slots.get(code)
        if term is None or credits is None or not ltpc:
            raise ValueError(f"incomplete curriculum data for {code}")
        if slot and slot_terms.setdefault(slot, term) != term:
            raise ValueError(f"options in {slot} disagree on the curriculum semester")
        if slot and code in own_cores:
            raise ValueError(f"{code} is both a compulsory course and an elective option")
        courses.append(dict(
            code=code, title=name, credits=float(credits),
            semester=term if code in own_cores or slot else None,
            semester_offered="Odd" if term % 2 else "Even",
            course_type="Core" if code in own_cores else ("Dept_Elective" if slot and slot.startswith("DE-")
                                                          else "Open_Elective" if slot else "Extra"),
            elective_slot=slot,
            weekly_workload_hrs=0.0 if summer else sum(float(part) for part in ltpc.split("-")[:3]),
            prereqs=(first_year if term >= ordinance.THIRD_YEAR_FIRST_SEM or code in third_year_extras
                     else []),
            offered_semesters=constraints.offered_semesters.get(code),
            teaches={skill: 1.0 for skill in kg.course_skills(code) if skill in targets} if targets else {},
        ))
    graph = KnowledgeGraph(dict(programme=programme, courses=courses, micro=[], resources=[], milestones=[], goals=[]))
    labels = {code: human_code or code for code, _, human_code, *_ in rows}
    return graph, own_cores, slot_terms, labels


def semester_plan(onboarding, student: str, at: datetime, *, placements: dict[str, int] | None = None) -> dict:
    """Build and verify the remaining course schedule using facts known at at."""
    at = utc(at)
    engine = onboarding.eng
    facts = store.facts_at(engine.conn, student, at)
    profile = facts.profile
    if not profile.programme or profile.semester is None:
        raise ValueError("save a programme and semester before generating a semester plan")
    options = SemesterConstraints.model_validate(profile.constraints.get("semester_plan", {}))
    goal_maps = onboarding.skill_maps(student, at)
    goal_map = goal_maps[0] if goal_maps else None
    weights = {entry.skill_id: entry.weight for entry in goal_map.entries
               if entry.group in ("ready", "locked")} if goal_map else {}
    goal_id = goal_map.goal_id if goal_map else "degree"
    goal = Goal(goal_id, goal_map.goal_name if goal_map else "Degree", dict.fromkeys(weights, 1.0), weights, [])
    states = {skill: SkillKTState(skill_id=skill, alpha=1, beta=1, p_mastery=0.5) for skill in weights}

    if profile.semester > options.last_semester + 1:
        raise ValueError("current semester is beyond the planning horizon")
    failed = options.failed_courses
    if any(term >= profile.semester for term in failed.values()):
        raise ValueError("failed semester must precede the semester being planned")
    graph, cores, slot_terms, labels = _catalogue(
        engine.conn, engine.kg, profile.programme, options, weights, set(failed))
    grades = {grade.course_id: grade.grade for grade in facts.grades if grade.completed_at <= at}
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
    assumed = {code for code, term in cores.items() if term < profile.semester
               and code not in grades and code not in profile.not_passed and code not in failed and code not in completed
               and not (term >= ordinance.THIRD_YEAR_FIRST_SEM
                        and any(failure < term <= cleared for failure, cleared in first_year_holds))}
    completed.update(dict.fromkeys(assumed, minimum_pass))
    unknown = (set(profile.not_passed) | (grades.keys() - completed.keys())) - completed.keys() - failed.keys()
    elective_ids = {code for code, course in graph.courses.items() if course.elective_slot}
    course_pairs = [
        (a, b) for a, b in options.mutex_course_pairs
        if a != b and {a, b} <= (cores.keys() | elective_ids) and {a, b} & elective_ids
    ]
    planning_profile = StudentProfile(
        student_id=student, programme=profile.programme, year=profile.year or (profile.semester + 1) // 2,
        cgpa=options.cpi or 0.0, cgpa_known=options.cpi is not None,
        consecutive_low_cpi_semesters=options.consecutive_low_cpi_semesters,
        approved_overloads=options.approved_overloads, failed_courses=failed, summer_recovery=options.summer_recovery,
        goal_id=goal_id, completed_courses=completed, remaining_open_electives=None,
        next_sem_credit_headroom=options.next_sem_credit_headroom, weekly_hours_available=profile.hours_per_week or 0,
        mutex_course_pairs=course_pairs, locked_out_nodes=options.rejected_courses,
        current_semester=profile.semester, last_semester=options.last_semester,
    )
    rules = {
        **REAL_RULES, "keep_curriculum_terms": True, "planned_load_only": True, "prefer_programme": True,
    }
    requests = [macro.Request(code, term) for code, term in sorted((placements or {}).items())]
    result = macro.solve_macro(planning_profile, goal, graph, states, requests, rules)
    plan = asdict(result)
    plan["standing"] = ordinance.standing(options.cpi, options.consecutive_low_cpi_semesters)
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
    plan["slot_semesters"] = slot_terms
    plan["course_codes"] = labels
    plan["load"] = {
        term: {
            "credits": sum(graph.courses[code].credits for code in codes),
            "weekly_contact_hours": sum(graph.courses[code].weekly_workload_hrs for code in codes),
        }
        for term, codes in result.semesters.items()
    }
    plan["overload"] = {term: ordinance.overload_status(planning_profile, term) for term in result.semesters}
    plan["status"] = "INCOMPLETE" if plan["status"] == "OK" and any(
        programme.get(key) for key in ("not_placed", "backlog_cores", "missed_slots")) else plan["status"]
    return plan


def record_repeat_result(onboarding, student: str, at: datetime, *, course: str, term: int,
                         route: Literal["summer", "regular"], passed: bool, next_semester: int) -> dict:
    """Apply a recorded repeat outcome and return the next verified plan in one transaction."""
    at = utc(at)
    conn = onboarding.eng.conn
    if route not in ("summer", "regular") or not 1 <= term < next_semester <= 12:
        raise ValueError("provide the repeat term and a later planning semester")
    with conn.transaction():
        conn.execute("SELECT student_id FROM p2_student WHERE student_id = %s FOR UPDATE", (student,))
        latest = conn.execute("SELECT max(recorded_at) FROM p2_student_profile WHERE student_id = %s",
                              (student,)).fetchone()[0]
        if latest is not None and at < latest:
            raise ValueError("repeat result predates the latest student profile")
        profile = store.profile_at(conn, student, at)
        options = SemesterConstraints.model_validate(profile.constraints.get("semester_plan", {}))
        failure = options.failed_courses.get(course)
        if failure is None or course in options.passed_courses or (route == "regular" and term != failure + 2) or (
            route == "summer" and options.summer_recovery.get(term, {}).get(course) != "repeat"
        ):
            raise ValueError(f"{course} has no recorded {route} repeat for semester {term}")
        if profile.semester is None or next_semester < profile.semester:
            raise ValueError("cannot move the current semester backwards")
        not_passed = set(profile.not_passed)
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
        constraints = {**profile.constraints, "semester_plan": options.model_dump(mode="json")}
        store.set_profile(conn, student, at, semester=next_semester, year=(next_semester + 1) // 2,
                          not_passed=sorted(not_passed), constraints=constraints)
        return semester_plan(onboarding, student, at)
