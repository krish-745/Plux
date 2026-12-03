"""Postgres inputs and verified CP-SAT course plans for Prototype 2."""

from dataclasses import asdict
from datetime import date, datetime
from itertools import product
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from experiments.prototype_1 import macro, ordinance
from experiments.prototype_1.graph import Goal, KnowledgeGraph
from experiments.prototype_1.rules import REAL_RULES
from experiments.prototype_1.schemas import MinorChoiceGroup, SkillKTState, StudentProfile
from experiments.prototype_1.verify import verify_plan
from experiments.prototype_2 import calendar_plan, minor_catalogue, split_allocator, store
from experiments.prototype_2.engine import utc

class SemesterConstraints(BaseModel):
    """Stored under p2_student_profile.constraints['semester_plan']."""

    cpi: float | None = Field(default=None, ge=0, le=10)
    spi_last: float | None = Field(default=None, ge=0, le=10)
    goal_cpi_target: float | None = Field(default=None, ge=0, le=10)
    split_preset: split_allocator.Preset = "BALANCED"
    goal_sprint_windows: list[tuple[date, date]] = Field(default_factory=list)
    registered_courses: dict[int, list[str]] = Field(default_factory=dict)
    consecutive_low_cpi_semesters: int = Field(default=0, ge=0)
    last_semester: int = Field(default=8, ge=1, le=12)
    failed_courses: dict[str, int] = Field(default_factory=dict)
    first_failed_semesters: dict[str, int] = Field(default_factory=dict)
    passed_courses: set[str] = Field(default_factory=set)
    repeat_pass_terms: dict[str, int] = Field(default_factory=dict)
    summer_recovery: dict[int, dict[str, Literal["repeat", "supplementary_exam"]]] = Field(default_factory=dict)
    offered_semesters: dict[str, list[int]] = Field(default_factory=dict)
    approved_overloads: dict[int, str] = Field(default_factory=dict)
    approved_backlog_cap_exemptions: dict[int, set[str]] = Field(default_factory=dict)
    approved_minor_additions: dict[int, dict[str, str]] = Field(default_factory=dict)
    approved_minor_semester_exceptions: dict[int, set[str]] = Field(default_factory=dict)
    admitted_minor_id: str | None = None
    next_sem_credit_headroom: float | None = Field(default=None, ge=0, multiple_of=0.1)
    mutex_course_pairs: list[tuple[str, str]] = Field(default_factory=list)
    rejected_courses: set[str] = Field(default_factory=set)

    @model_validator(mode="after")
    def validate_terms(self):
        if any(start > end for start, end in self.goal_sprint_windows):
            raise ValueError("goal sprint start must not be after its end")
        if any(not 1 <= term <= 12 or len(set(codes)) != len(codes)
               for term, codes in self.registered_courses.items()):
            raise ValueError("registrations need a valid semester and unique course codes")
        terms = [*self.failed_courses.values(), *self.first_failed_semesters.values(), *self.summer_recovery, *self.approved_overloads, *self.repeat_pass_terms.values()]
        terms.extend(term for offerings in self.offered_semesters.values() for term in offerings)
        terms.extend(self.approved_minor_additions)
        terms.extend(self.approved_backlog_cap_exemptions)
        terms.extend(self.approved_minor_semester_exceptions)
        if any(not 1 <= term <= 12 for term in terms):
            raise ValueError("course and approval semesters must be between 1 and 12")
        if any(not minor.strip() for additions in self.approved_minor_additions.values()
               for minor in additions.values()):
            raise ValueError("each approved minor addition needs a minor ID")
        if any(term % 2 for term in self.summer_recovery):
            raise ValueError("summer recovery follows an even semester")
        if any(sum(route == "supplementary_exam" for route in courses.values()) > ordinance.MAX_SUMMER_COURSES
               for courses in self.summer_recovery.values()):
            raise ValueError("confirmed supplementary exams exceed the summer recovery limit")
        if any(term > self.failed_courses.get(code, 0) for code, term in self.first_failed_semesters.items()):
            raise ValueError("first failure must be at or before the most recent failure")
        if not self.repeat_pass_terms.keys() <= self.failed_courses.keys() & self.passed_courses:
            raise ValueError("a repeat pass needs a recorded failure and a passed course")
        if any(term < self.failed_courses[code] for code, term in self.repeat_pass_terms.items()):
            raise ValueError("a repeat pass cannot predate the failure")
        return self


def _catalogue(conn, kg, programme, constraints, targets, goal_id, repeat_ids, recorded_minor_courses):
    slots = {}
    for slot, course in conn.execute(
        """SELECT DISTINCT slot, course_id FROM kg_programme_slots
           WHERE programme = %s ORDER BY slot, course_id""", (programme,)
    ).fetchall():
        if course in slots and slots[course] != slot:
            raise ValueError(f"{course} belongs to multiple slots in {programme}")
        slots[course] = slot
    minor_additions = recorded_minor_courses.union(*constraints.approved_minor_additions.values())
    extras = set(constraints.approved_overloads.values()) | minor_additions | repeat_ids
    rows = conn.execute(
        """SELECT id, name, course_code, semester, course_type, credits, ltpc, summer, programmes
           FROM kg_courses
           WHERE (course_type = 'Core' AND %s = ANY(programmes)) OR id = ANY(%s)
           ORDER BY id""", (programme, sorted(set(slots) | extras))
    ).fetchall()
    own_cores = {code: sem for code, _, _, sem, kind, _, _, _, progs in rows
                 if kind == "Core" and programme in (progs or ())}
    minor_data = {
        code: (title, semester, credits, hours, skills)
        for code, title, semester, credits, hours, skills in conn.execute(
            """SELECT c.course_id, c.title, c.semester, c.credits, c.contact_hours, w.skill_weights
               FROM p2_minor_course c LEFT JOIN p2_minor_course_goal_weight w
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
    if not own_cores or not slots:
        raise ValueError(f"no complete semester curriculum loaded for {programme}")
    missing = (set(slots) | extras) - {row[0] for row in rows}
    if missing:
        raise ValueError(f"courses missing from catalogue: {', '.join(sorted(missing))}")
    first_year = sorted(code for code, term in own_cores.items()
                        if term is not None and term <= ordinance.FIRST_YEAR_LAST_SEM)
    third_year_extras = {code for term, code in constraints.approved_overloads.items()
                         if term >= ordinance.THIRD_YEAR_FIRST_SEM}
    third_year_extras.update(code for term, codes in constraints.approved_minor_additions.items()
                             if term >= ordinance.THIRD_YEAR_FIRST_SEM for code in codes)
    slot_terms = {}
    courses = []
    for code, name, _, term, _, credits, ltpc, summer, _ in rows:
        slot = major_slots.get(code)
        if term is None or credits is None or (not ltpc and code not in minor_data):
            raise ValueError(f"incomplete curriculum data for {code}")
        if slot and slot_terms.setdefault(slot, term) != term:
            raise ValueError(f"options in {slot} disagree on the curriculum semester")
        if slot and code in own_cores:
            raise ValueError(f"{code} is both a compulsory course and an elective option")
        offerings = constraints.offered_semesters.get(code)
        if code in minor_data:
            allowed = {term} | {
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
            teaches = {skill: weight / targets[skill] for skill, weight in (minor_data[code][4] or {}).items()
                       if targets.get(skill, 0) > 0}
        else:
            teaches = {skill: 1.0 for skill in kg.course_skills(code) if skill in targets} if targets else {}
        courses.append(dict(
            code=code, title=name, credits=float(credits),
            semester=term if code in own_cores or slot else None,
            semester_offered="Odd" if term % 2 else "Even",
            course_type="Core" if code in own_cores else ("Dept_Elective" if slot and slot.startswith("DE-")
                                                          else "Open_Elective" if slot else "Extra"),
            elective_slot=slot,
            weekly_workload_hrs=float(hours) if hours is not None else 0.0,
            prereqs=(first_year if term >= ordinance.THIRD_YEAR_FIRST_SEM or code in third_year_extras
                     else []),
            offered_semesters=offerings,
            teaches=teaches,
        ))
    graph = KnowledgeGraph(dict(programme=programme, courses=courses, micro=[], resources=[], milestones=[], goals=[]))
    labels = {code: human_code or code for code, _, human_code, *_ in rows}
    return graph, own_cores, slot_terms, labels, minor_data


def _admitted_minor_courses(conn, programme, first_term, options, minor_id, completed_major):
    """Turn a confirmed admission into approved placements in the published curriculum."""
    if minor_id is None:
        return options, {}, {}
    requirements = conn.execute(
        """SELECT r.course_id, c.semester, r.choice_group
           FROM p2_minor_requirement r JOIN p2_minor_course c USING (course_id)
           WHERE r.minor_id = %s ORDER BY r.course_id""", (minor_id,)
    ).fetchall()
    required = {code: term for code, term, group in requirements if group is None}
    eligible = {code: term for code, term, _ in requirements}
    major_only = completed_major | set(options.failed_courses) | {
        code for (code,) in conn.execute(
            "SELECT id FROM kg_courses WHERE course_type = 'Core' AND %s = ANY(programmes)", (programme,)
        ).fetchall()
    }
    additions = {
        term: {code: minor for code, minor in courses.items() if minor == minor_id}
        for term, courses in options.approved_minor_additions.items()
    }
    explicit = set().union(*additions.values())
    automatic = {}
    for code, normal_term in eligible.items():
        if code in major_only or code in options.rejected_courses:
            continue
        terms = {normal_term} | {
            term for term, codes in options.approved_minor_semester_exceptions.items() if code in codes
        }
        automatic[code] = {term for term in terms if first_term <= term <= options.last_semester}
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


def recommend_minors(conn, goal_id: str, programme: str | None, weights: dict[str, float],
                     options: SemesterConstraints) -> list[dict]:
    if not programme or not weights or options.admitted_minor_id is not None:
        return []
    skills = {
        code: {skill: value for skill, value in row.items() if skill in weights} for code, row in conn.execute(
            """SELECT course_id, skill_weights FROM p2_minor_course_goal_weight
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


def transcripts(conn, student: str, at: datetime, programme: str | None) -> dict:
    """Return independent major and minor records as known at the requested time."""
    rows = conn.execute(
        """SELECT g.course_id, c.course_code, COALESCE(m.title, c.name), COALESCE(m.credits, c.credits),
                  g.grade, g.completed_at, g.minor_id
           FROM p2_course_grade g LEFT JOIN kg_courses c ON c.id = g.course_id
           LEFT JOIN p2_minor_course m ON m.course_id = g.course_id AND g.minor_id IS NOT NULL
           WHERE g.student_id = %s AND g.completed_at <= %s
             AND COALESCE(g.recorded_at, g.completed_at) <= %s
           ORDER BY g.completed_at, g.course_id""",
        (student, at, at),
    ).fetchall()
    major = {"programme_id": programme, "courses": [], "earned_credits": 0.0}
    minor = {"minor_id": None, "courses": [], "earned_credits": 0.0}
    for code, label, title, credits, grade, completed_at, minor_id in rows:
        record = major if minor_id is None else minor
        if minor_id is not None:
            minor["minor_id"] = minor_id
        passed = round(float(grade), 6) >= ordinance.PASS_GRADE_POINT / 10
        record["courses"].append({
            "course_id": code, "course_code": label or code, "title": title,
            "credits": float(credits) if credits is not None else None,
            "grade": float(grade), "passed": passed, "completed_at": completed_at.isoformat(),
        })
        if passed and credits is not None:
            record["earned_credits"] += float(credits)
    for record in (major, minor):
        if any(course["passed"] and course["credits"] is None for course in record["courses"]):
            record["earned_credits"] = None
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
    calendar = calendar_plan.CalendarOptions.model_validate(profile.constraints.get("academic_calendar", {}))
    if options.admitted_minor_id and not engine.conn.execute(
        "SELECT 1 FROM p2_minor WHERE minor_id = %s", (options.admitted_minor_id,)
    ).fetchone():
        raise ValueError("unknown admitted minor ID")
    records = transcripts(engine.conn, student, at, profile.programme)
    minor_record = records["minor"]
    recorded_minor_id = minor_record["minor_id"] if minor_record else None
    if recorded_minor_id and options.admitted_minor_id and recorded_minor_id != options.admitted_minor_id:
        raise ValueError("the admitted minor differs from the student's minor transcript")
    active_minor_id = recorded_minor_id or options.admitted_minor_id
    recorded_minor_courses = {row["course_id"] for row in minor_record["courses"]} if minor_record else set()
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
    grades = {grade.course_id: grade.grade for grade in facts.grades if grade.completed_at <= at}
    options, minor_required, minor_unavailable = _admitted_minor_courses(
        engine.conn, profile.programme, profile.semester, options, active_minor_id,
        grades.keys() | options.passed_courses,
    )
    graph, cores, slot_terms, labels, minor_data = _catalogue(
        engine.conn, engine.kg, profile.programme, options, weights, goal_id, set(failed), recorded_minor_courses)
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
    assumed = {code for code, term in cores.items() if term < profile.semester
               and code not in grades and code not in recorded_minor_courses
               and code not in profile.not_passed and code not in failed and code not in completed
               and not (term >= ordinance.THIRD_YEAR_FIRST_SEM
                        and any(failure < term <= cleared for failure, cleared in first_year_holds))}
    completed.update(dict.fromkeys(assumed, minimum_pass))
    unknown = (set(profile.not_passed) | (grades.keys() - completed.keys())) - completed.keys() - failed.keys()
    open_backlogs = set(failed) - completed.keys()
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
               FROM p2_minor_requirement r JOIN p2_minor_course c USING (course_id)
               WHERE r.minor_id = ANY(%s) AND r.choice_group IS NOT NULL
               GROUP BY r.minor_id, r.choice_group ORDER BY r.minor_id, r.choice_group""", (considered_minors,)
        ).fetchall()
    }
    planning_profile = StudentProfile(
        student_id=student, programme=profile.programme, year=profile.year or (profile.semester + 1) // 2,
        cgpa=options.cpi or 0.0, cgpa_known=options.cpi is not None,
        consecutive_low_cpi_semesters=options.consecutive_low_cpi_semesters,
        approved_overloads=options.approved_overloads, failed_courses=failed, summer_recovery=options.summer_recovery,
        approved_backlog_cap_exemptions=options.approved_backlog_cap_exemptions,
        approved_minor_additions=options.approved_minor_additions,
        recorded_minor_id=active_minor_id,
        completed_minor_courses={row["course_id"] for row in minor_record["courses"] if row["passed"]}
        if minor_record else set(),
        minor_choice_groups={
            **minor_choices,
            **{f"required_{code}": MinorChoiceGroup(minor_id=active_minor_id, courses=(code,))
               for code in minor_required},
        },
        goal_id=goal_id, completed_courses=completed, remaining_open_electives=None,
        next_sem_credit_headroom=options.next_sem_credit_headroom, weekly_hours_available=profile.hours_per_week or 0,
        mutex_course_pairs=course_pairs, locked_out_nodes=options.rejected_courses,
        current_semester=profile.semester, last_semester=options.last_semester,
    )
    rules = {
        **REAL_RULES, "keep_curriculum_terms": True, "planned_load_only": True, "prefer_programme": True,
        "current_term_load_preference": {
            "credits": policy["preferred_credits"], "contact_hours": policy["preferred_contact_hours"],
        },
    }
    confirmed = {code: term for term, codes in options.registered_courses.items() if term >= profile.semester
                 for code in codes if code not in completed}
    requests = [macro.Request(code, term) for code, term in sorted({**(placements or {}), **confirmed}.items())]
    result = macro.solve_macro(planning_profile, goal, graph, states, requests, rules)
    plan = asdict(result)
    plan["standing"] = ordinance.standing(options.cpi, options.consecutive_low_cpi_semesters)
    plan["advising_policy"] = policy
    registration_conflicts = {
        code: term for code, term in confirmed.items() if code not in result.semesters.get(term, ())
    }
    if registration_conflicts:
        raise ValueError(f"registered courses conflict with the verified semester plan: {registration_conflicts}")
    summer_repeats = result.programme.get("backlog_recovery", {}).get("summer", {})
    verified_recovery = {
        term: {code: route for code, route in courses.items() if code in open_backlogs
               and (route == "supplementary_exam" or summer_repeats.get(code) == term)}
        for term, courses in options.summer_recovery.items()
    }
    snapshot = calendar_plan.term_snapshot(
        calendar_day, profile.semester, calendar, result.semesters, options.registered_courses, verified_recovery,
    )
    plan["calendar_snapshot"] = snapshot.to_json()
    plan["academic_year"] = calendar_plan.academic_year(snapshot, calendar, calendar_day)
    goal_skills = engine.kg.goal_needs(goal_id) if goal_map else {}
    year_courses = {code for term in plan["academic_year"]["terms"].values() for code in term["course_ids"]}
    course_goal_value = {}
    for code in sorted(year_courses):
        shared = sorted(goal_skills.keys() & set(engine.kg.course_skills(code)))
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
    plan["slot_semesters"] = slot_terms
    plan["course_codes"] = labels
    plan["transcripts"] = records
    plan["admitted_minor_id"] = active_minor_id
    plan["minor_recommendations"] = (
        [] if recorded_minor_id else recommend_minors(engine.conn, goal_id, profile.programme, weights, options)
    )
    plan["major_semesters"] = {}
    plan["minor_semesters"] = {}
    plan["minor_semester_conflicts"] = [
        {"course_id": code, "requested_semester": term, "normal_semester": minor_data[code][1]}
        for term, additions in sorted(options.approved_minor_additions.items())
        for code in sorted(additions)
        if profile.semester <= term <= options.last_semester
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
        if codes and credits < ordinance.MIN_CREDITS_PER_SEM:
            plan["load"][term]["warning"] = (
                f"Planned load is {credits:g} credits, below the normal "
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
        any(programme.get(key) for key in ("not_placed", "backlog_cores", "missed_slots"))
        or any(choice["status"] == "unfilled" for choice in plan["minor_choices"].values())
        or any(course["status"] == "unfilled" for course in plan["minor_required_courses"].values())
    ):
        plan["status"] = "INCOMPLETE"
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
