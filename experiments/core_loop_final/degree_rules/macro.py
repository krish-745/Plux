"""Module 9: the multi-semester course solver (CP-SAT), with minimal conflicts for impossible requests.

Every hard rule is a named group guarded by an assumption literal. When a student's request makes
the model infeasible, a deletion filter over those groups finds a minimal unsatisfiable subset
(MUS), and the closest valid plan drops only the student requests in it.
Deterministic: one worker, fixed seed, fixed time limit in deterministic units.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from experiments.core_loop_final.degree_rules.backlog import Recovery
from experiments.core_loop_final.degree_rules.graph import Goal, KnowledgeGraph, fixed_load
from experiments.core_loop_final.degree_rules.ordinance import (
    ECON_ELECTIVE_MIN_COURSES,
    ECON_ELECTIVE_TERMS,
    MIN_CPI,
    MIN_CREDITS_PER_SEM,
    MIN_REGISTRATIONS_DEPT_ELECTIVE,
    MIN_REGISTRATIONS_OPEN_ELECTIVE,
    SEM7_ONLINE_CREDIT_THRESHOLD,
    overload_status,
    programme_total_credits,
)
from experiments.core_loop_final.degree_rules.rules import DEFAULT_RULES
from experiments.core_loop_final.degree_rules.schemas import SkillKTState, StudentProfile

SCALE = 100


@dataclass
class Request:
    """A student's placement request: put `course` in `semester`."""

    course: str
    semester: int

    @property
    def group(self) -> str:
        return f"USER_PLACE_{self.course}_S{self.semester}"


@dataclass
class MacroResult:
    status: str  # OK | INFEASIBLE_RELAXED
    semesters: dict[int, list[str]]
    excluded: dict[str, str]  # course -> why it can't be planned
    self_paced: list[str]  # goal topics no planned course covers: the weekly OER pool takes them
    mus: list[str] = field(default_factory=list)
    dropped_requests: list[str] = field(default_factory=list)
    programme: dict = field(default_factory=dict)  # what the programme requires and how it was met (see requirements)


@dataclass
class Requirements:
    """What a student's own programme requires from the semesters still ahead. Empty for a student of another
    programme (the catalogue holds one programme's semesters and slots) and for the mock seed."""

    cores: list[str] = field(default_factory=list)  # compulsory, not completed, programme semester still ahead
    slots: dict[str, list[str]] = field(default_factory=dict)  # slot still ahead and not yet used -> its options
    backlog_cores: list[str] = field(default_factory=list)  # compulsory, semester already passed, not completed
    missed_slots: list[str] = field(default_factory=list)  # slot whose semester passed with no course taken

    @property
    def courses(self) -> set[str]:
        return set(self.cores) | {c for opts in self.slots.values() for c in opts}


def requirements(profile: StudentProfile, kg: KnowledgeGraph, recovery: Recovery | None = None) -> Requirements:
    """Require upcoming courses and earlier requirements deferred by a recorded backlog.

    Other missed requirements remain visible even where the transcript has no recorded failure.
    """
    if not kg.follows_programme(profile.programme):
        return Requirements()
    cur, last, done = profile.current_semester, profile.last_semester, profile.completed_courses
    affected = recovery.affected if recovery else {}
    r = Requirements()
    for c in sorted(kg.courses.values(), key=lambda c: c.code):
        if c.course_type != "Core" or c.semester is None or c.code in done:
            continue
        term = profile.elapsed_term(c.semester)
        if (term <= last or profile.withdrawal_terms) and (term >= cur or c.code in affected):
            r.cores.append(c.code)
        elif term < cur:
            r.backlog_cores.append(c.code)
    online_slots = profile.internship_online_slots
    for slot, opts in sorted(kg.slots().items()):
        sem = kg.courses[opts[0]].semester
        opts = sorted(set(opts) | {c for c, mapped in online_slots.items() if mapped == slot and c in kg.courses})
        if any(o in done for o in opts):
            continue
        if sem is None:
            continue
        term = profile.elapsed_term(sem)
        if (term <= last or profile.withdrawal_terms) and (
            term >= cur
            or any(code in affected for code in opts)
            or (recovery is not None and slot in recovery.pending_elective_slots)
        ):
            r.slots[slot] = opts
        elif term < cur:
            r.missed_slots.append(slot)
    return r


def semesters(profile: StudentProfile) -> list[int]:
    return list(range(profile.current_semester, profile.last_semester + 1))


def offered_in(course_offered: str, sem: int) -> bool:
    return course_offered == "Both" or (course_offered == "Odd") == (sem % 2 == 1)


def allowed_in(course, sem: int, current: int) -> bool:
    """A course runs in its programme semester only: a semester 3 course is not interchangeable with a semester 5
    one because both are odd. A course whose programme semester has passed (a backlog) can be retaken in a later
    semester of the same parity. A course with no programme semester (the mock seed) follows its Odd/Even offer."""
    if course.semester is None:
        return offered_in(course.semester_offered, sem)
    if course.semester >= current:
        return sem == course.semester
    return sem >= current and (sem - course.semester) % 2 == 0


def semester_offerings(course, profile, recovery, rules) -> list[int]:
    terms = recovery.regular_offerings(course, profile)
    internship_term = profile.elapsed_term(7)
    if profile.approved_sem7_internship:
        if course.code in profile.internship_online_slots:
            return [internship_term] if profile.current_semester <= internship_term <= profile.last_semester else []
        if course.semester == 7:
            return [
                t for t in range(max(profile.current_semester, profile.elapsed_term(5)), profile.last_semester + 1)
                if t != internship_term and (course.offered_semesters is None or t in course.offered_semesters)
            ]
    if (rules.get("keep_curriculum_terms") and course.semester is not None
            and course.code not in recovery.pending and course.code not in recovery.affected
            and course.code not in recovery.dd_improvements
            and course.elective_slot not in recovery.pending_elective_slots):
        target = profile.elapsed_term(course.semester)
        if profile.withdrawal_terms and course.offered_semesters is None:
            return [target] if profile.current_semester <= target <= profile.last_semester else []
        return [term for term in terms if term == target]
    return terms


def course_pair_group(pair, *, preference: bool = False) -> str:
    a, b = sorted(pair)
    return f"{'USER_' if preference else ''}MUTEX_{a}_{b}"


def unmet_targets(goal: Goal, states: dict[str, SkillKTState], profile: StudentProfile) -> list[str]:
    return sorted(
        t for t in goal.targets if not states[t].proficiency_demonstrated and t not in profile.locked_out_nodes
    )


def _is_revised_curriculum(version: str | None) -> bool:
    v = (version or "").lower()
    return "nep" in v or "2020" in v or "revised" in v


def _is_ep_programme(programme: str | None) -> bool:
    return (programme or "").strip().lower() in ("ep", "engineering physics", "engineering_physics")


def _elective_ineligible_reason(course, profile: StudentProfile) -> str | None:
    if course.ide_permission_denial:
        return f"IDE_NOT_OPEN_TO_PROGRAMME ({profile.programme}; {course.ide_permission_denial})"
    if course.ide_confirmed_terms is not None and not course.ide_confirmed_terms:
        return "IDE_PERMISSION_NOT_CONFIRMED"
    if _is_revised_curriculum(profile.curriculum_version) and _is_ep_programme(profile.programme):
        if course.elective_slot == "DE-IV" and course.semester == 8 and course.code != "PHX110":
            return "EP_STARRED_DE_IV_PHX110_ONLY"
    if course.course_type not in ("Dept_Elective", "Open_Elective"):
        return None
    if (course.outside_department_only or (course.elective_slot or "").startswith("IDE-")) and (
        course.offering_department and course.offering_department == profile.programme
    ):
        return f"NOT_OPEN_TO_HOME_DEPARTMENT ({profile.programme})"
    student_status = profile.dept_elective_offerings.get(course.code)
    if student_status == "cancelled" or (student_status is None and course.running_status == "cancelled"):
        return "ELECTIVE_NOT_RUNNING"
    min_regs = (
        MIN_REGISTRATIONS_DEPT_ELECTIVE if course.course_type == "Dept_Elective"
        else MIN_REGISTRATIONS_OPEN_ELECTIVE
    )
    if student_status != "confirmed" and course.registrations is not None and course.registrations < min_regs:
        return f"ELECTIVE_BELOW_MIN_REGISTRATIONS ({course.registrations} < {min_regs})"
    return None


def _is_tentative_elective(course, profile: StudentProfile) -> bool:
    if _is_revised_curriculum(profile.curriculum_version) and _is_ep_programme(profile.programme):
        if course.elective_slot == "DE-IV" and course.semester == 8 and course.code != "PHX110":
            return "EP_STARRED_DE_IV_PHX110_ONLY"
    if course.course_type not in ("Dept_Elective", "Open_Elective"):
        return False
    student_status = profile.dept_elective_offerings.get(course.code)
    if student_status == "confirmed":
        return False
    if student_status == "tentative":
        return True
    return course.running_status != "confirmed"


def candidates(
    profile: StudentProfile, goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], requests: list[Request],
    req: Requirements | None = None, recovery: Recovery | None = None, summer_repeats: dict[str, int] | None = None,
) -> tuple[list[str], dict[str, str]]:
    recovery = recovery or Recovery(profile, kg)
    req = req or requirements(profile, kg, recovery)
    summer_repeats = summer_repeats or {}
    online_slots = profile.internship_online_slots
    curriculum_slots = kg.slots()
    unmet = set(unmet_targets(goal, states, profile))
    # courses that serve the goal or were asked for, and everything they need first: a prerequisite
    # that teaches nothing the goal wants still has to be plannable, or the course behind it is lost
    considered: set[str] = set()
    todo = [r.course for r in requests] + list(goal.courses)
    todo += [code for code, c in kg.courses.items() if unmet & set(c.teaches)]
    todo += sorted(req.courses | recovery.pending)  # the programme's own, whatever the goal
    if kg.follows_programme(profile.programme):
        todo += sorted(kg.econ_electives)
    dd_improvements = recovery.dd_improvements
    todo += list(profile.approved_overloads.values()) + sorted(dd_improvements) + sorted(online_slots)
    if profile.project_stages:
        todo += list(profile.project_stages)
    todo += [code for codes in profile.approved_minor_additions.values() for code in codes]
    while todo:
        c = todo.pop()
        if c in considered or c not in kg.courses:
            continue
        considered.add(c)
        todo += sorted(recovery.prerequisites[c])
    cands, excluded = [], {}
    required = (
        set(req.cores)
        | set(req.backlog_cores)
        | {code for code in recovery.pending if not kg.courses[code].elective_slot}
        | dd_improvements
    )
    for code in sorted(considered):
        c = kg.courses[code]
        if ((code in profile.completed_courses and code not in dd_improvements)
                or code in profile.completed_minor_courses or code in summer_repeats):
            continue
        if recovery.first_year_clearance_holds and all(
            recovery.blocks_registration(c, term) for term in semesters(profile)
        ):
            excluded[code] = "FIRST_YEAR_CLEARANCE_REQUIRED"
            continue
        if c.is_nptel or code in profile.sem7_internship_online_electives:
            slot = online_slots.get(code)
            if slot not in curriculum_slots or (c.elective_slot is not None and c.elective_slot != slot):
                excluded[code] = "SEM7_ONLINE_IDE_NOT_APPROVED"
                continue
            if c.course_type == "Core":
                excluded[code] = "SEM7_ONLINE_CORE_NOT_ALLOWED"
                continue
        if code in profile.locked_out_nodes and code not in required:
            excluded[code] = "REJECTED_BY_STUDENT"
        elif (elective_reason := _elective_ineligible_reason(c, profile)) is not None:
            excluded[code] = elective_reason
        elif profile.cgpa < c.min_cgpa:
            excluded[code] = f"CGPA_BELOW_MIN ({profile.cgpa} < {c.min_cgpa})"
        elif any(p not in profile.completed_courses and p not in kg.courses for p in recovery.prerequisites[code]):
            excluded[code] = "PREREQ_UNKNOWN"
        else:
            cands.append(code)
    # a course whose prerequisite is neither done nor plannable can't be planned either
    changed = True
    while changed:
        changed = False
        for code in list(cands):
            for p in sorted(recovery.prerequisites[code]):
                if (p not in profile.completed_courses and p not in summer_repeats
                        and p not in profile.academic_records.pending_grade_changes and p not in cands):
                    cands.remove(code)
                    excluded[code] = f"PREREQ_NOT_PLANNABLE ({p})"
                    changed = True
                    break
    return cands, excluded


def _earliest(course, current: int) -> int | None:
    """The first semester from now a course can run in (its own, or for a backlog the next of the same parity)."""
    if course.semester is None:
        return current
    if course.semester >= current:
        return course.semester
    return current + ((course.semester - current) % 2)


def blocked(code: str, profile: StudentProfile, kg: KnowledgeGraph, seen=None) -> str | None:
    """Why a course cannot be planned in time, or None: a prerequisite that is neither completed nor able to run in an
    earlier semester (recursively). Checked before solving, so an impossible requirement is reported, not searched."""
    seen = set() if seen is None else seen
    if code in seen:
        return None
    seen.add(code)
    c = kg.courses[code]
    mine = _earliest(c, profile.current_semester)
    for p in c.prereqs:
        if p in profile.completed_courses:
            continue
        if p not in kg.courses:
            return f"needs {p}, which is not in the catalogue"
        e = _earliest(kg.courses[p], profile.current_semester)
        if mine is not None and e is not None and e >= mine:
            return f"needs {p} first, and {p} cannot run before semester {mine}"
        why = blocked(p, profile, kg, seen)
        if why:
            return f"needs {p} first, which {why}"
    return None


class _Model:
    def __init__(self, profile, goal, kg, states, cands, requests, rules, req=None, recovery=None, summer_repeats=None):
        recovery = recovery or Recovery(profile, kg)
        req = req or requirements(profile, kg, recovery)
        summer_repeats = summer_repeats or {}
        self.m = cp_model.CpModel()
        self.sems = semesters(profile)
        self.cands = cands
        self.x = {(c, s): self.m.NewBoolVar(f"x_{c}_{s}") for c in cands for s in self.sems}
        self.groups: dict[str, cp_model.IntVar] = {}
        m, x, sems = self.m, self.x, self.sems
        self.req = req
        self.recovery = recovery
        online_slots = profile.internship_online_slots
        recovery_courses = (
            recovery.pending
            | recovery.dd_improvements
            | recovery.affected.keys()
            | {c for c in cands if kg.courses[c].elective_slot in recovery.pending_elective_slots}
            | online_slots.keys()
        )
        self.offerings = {
            c: semester_offerings(kg.courses[c], profile, recovery, rules)
            for c in cands if (rules.get("keep_curriculum_terms") or c in recovery_courses
                               or (profile.approved_sem7_internship and kg.courses[c].semester == 7)
                               or kg.courses[c].offered_semesters is not None)
        }
        def group(name):
            lit = self.groups.get(name)
            if lit is None:
                lit = self.groups[name] = m.NewBoolVar(name)
            return lit

        locked = rules.get("locked_current_courses")
        if locked is not None and profile.current_semester in sems:
            registration = group("CURRENT_REGISTRATION_LOCK")
            for code in cands:
                m.Add(x[code, profile.current_semester] == int(code in locked)).OnlyEnforceIf(registration)

        self.blocked: dict[str, str] = {}
        for c in sorted(recovery.pending - summer_repeats.keys()):
            if kg.courses[c].elective_slot in req.slots:
                continue
            if c in cands:
                m.Add(sum(x[c, s] for s in sems) == 1).OnlyEnforceIf(group(f"PROGRAMME_BACKLOG_{c}"))
        dd_improvements = recovery.dd_improvements
        for c in sorted(dd_improvements):
            if c in cands:
                m.Add(sum(x[c, s] for s in sems) == 1).OnlyEnforceIf(group(f"PROGRAMME_DD_IMPROVEMENT_{c}"))
        for c in req.cores:
            if c in recovery.pending or c in summer_repeats:
                continue
            why = None if c in recovery.affected else blocked(c, profile, kg)
            if why:
                self.blocked[c] = why
            elif c in cands:
                m.Add(sum(x[c, s] for s in sems) == 1).OnlyEnforceIf(group(f"PROGRAMME_CORE_{c}"))
        for slot, opts in req.slots.items():  # exactly one course in every elective slot still ahead
            if summer_repeats.keys() & set(opts):
                continue
            live = [c for c in opts if c in cands and (c in recovery_courses or not blocked(c, profile, kg))]
            if not live and opts:
                self.blocked[slot] = blocked(opts[0], profile, kg) or "no option can be planned"
            if live:
                m.Add(sum(x[c, s] for c in live for s in sems) == 1).OnlyEnforceIf(group(f"PROGRAMME_SLOT_{slot}"))
        internship_term = profile.elapsed_term(7)
        if profile.approved_sem7_internship and internship_term in sems:
            g = group("SEM7_INTERNSHIP")
            completed_online = profile.completed_courses.keys() & online_slots.keys() & kg.courses.keys()
            online_s7 = [c for c in cands if c in online_slots]
            for c in cands:
                if c not in online_slots:
                    m.Add(x[c, internship_term] == 0).OnlyEnforceIf(g)
            m.Add(len(completed_online) + sum(x[c, internship_term] for c in online_s7) <= 2).OnlyEnforceIf(g)
            completed_tenths = sum(round(kg.courses[c].credits * 10) for c in completed_online)
            planned_tenths = sum(round(kg.courses[c].credits * 10) * x[c, internship_term] for c in online_s7)
            m.Add(completed_tenths + planned_tenths < SEM7_ONLINE_CREDIT_THRESHOLD * 10).OnlyEnforceIf(g)
        req_credits = (
            profile.required_graduation_credits
            if profile.required_graduation_credits is not None
            else programme_total_credits(profile.programme)
        )
        if profile.enforce_graduation_credits and req_credits is not None:
            earned_tenths = sum(
                round(kg.courses[c].credits * 10)
                for c in profile.completed_courses
                if c in kg.courses and kg.courses[c].course_type != "EAA"
            )
            need_tenths = max(0, round(req_credits * 10) - earned_tenths)
            if need_tenths > 0:
                minor_codes = {
                    (c, t) for t, adds in profile.approved_minor_additions.items() for c in adds
                }
                eligible_major = [
                    (c, s) for c in cands for s in sems
                    if (c, s) not in minor_codes and c not in profile.completed_courses
                    and kg.courses[c].course_type != "EAA"
                ]
                g = group("GRADUATION_CREDITS")
                if not eligible_major:
                    m.AddBoolOr([]).OnlyEnforceIf(g)
                else:
                    m.Add(
                        sum(round(kg.courses[c].credits * 10) * x[c, s] for c, s in eligible_major) >= need_tenths
                    ).OnlyEnforceIf(g)
        if profile.project_stages:
            s1, s2 = profile.project_stages
            if s1 not in profile.completed_courses and s1 in cands and s2 in cands:
                g = group(f"PROJECT_STAGE_ORDER_{s1}_{s2}")
                for s in sems:
                    m.Add(sum(x[s1, t] for t in sems if t < s) >= 1).OnlyEnforceIf([g, x[s2, s]])
        self.econ_pool = kg.econ_requirement(profile)
        if self.econ_pool is not None:
            completed_econ = profile.completed_courses.keys() & self.econ_pool
            needed = ECON_ELECTIVE_MIN_COURSES - len(completed_econ)
            if needed > 0:
                econ_terms = {profile.elapsed_term(term) for term in ECON_ELECTIVE_TERMS}
                eligible = [x[c, s] for c in cands if c in self.econ_pool for s in sems if s in econ_terms
                            and c not in profile.approved_minor_additions.get(s, {})]
                m.Add(sum(eligible) >= needed).OnlyEnforceIf(group("PROGRAMME_ECON_ELECTIVES"))

        for c in cands:
            m.Add(sum(x[c, s] for s in sems) <= 1)
            course = kg.courses[c]
            g = group(f"OFFERED_{c}")
            for s in sems:
                if s in profile.withdrawal_terms:
                    m.Add(x[c, s] == 0)
                offered = (s in self.offerings[c] if c in self.offerings
                           else allowed_in(course, s, profile.current_semester))
                if not offered:
                    m.Add(x[c, s] == 0).OnlyEnforceIf(g)
                if recovery.blocks_registration(course, s):
                    m.Add(x[c, s] == 0)
                if course.ide_confirmed_terms is not None and s not in course.ide_confirmed_terms:
                    m.Add(x[c, s] == 0).OnlyEnforceIf(group(f"IDE_PERMISSION_{c}_S{s}"))
            for p in sorted(recovery.prerequisites[c]):
                if p in profile.completed_courses:
                    continue
                g = group(f"PREREQ_{p}_BEFORE_{c}")
                for s in sems:
                    if p in summer_repeats:
                        if s <= summer_repeats[p]:
                            m.Add(x[c, s] == 0).OnlyEnforceIf(g)
                    elif p in profile.academic_records.pending_grade_changes:
                        last_term = recovery.failed.get(p) or kg.courses[p].semester or 0
                        if s <= last_term:
                            m.Add(x[c, s] == 0).OnlyEnforceIf(g)
                    else:
                        m.Add(sum(x[p, t] for t in sems if t < s) >= 1).OnlyEnforceIf([g, x[c, s]])
        overload_policy = rules.get("course_overload") and kg.follows_programme(profile.programme)
        # Retaking a missed requirement is handled by the backlog rules.
        regular = req.courses | online_slots.keys() | set(req.backlog_cores) | recovery.pending | dd_improvements
        if kg.follows_programme(profile.programme):
            regular |= kg.econ_electives
        for slot in req.missed_slots:
            regular.update(kg.slots()[slot])
        if overload_policy and profile.approved_minor_additions:
            minor_choices = {}
            for term, additions in sorted(profile.approved_minor_additions.items()):
                for code, minor in sorted(additions.items()):
                    if minor not in minor_choices:
                        minor_choices[minor] = m.NewBoolVar(f"minor_{minor}")
                        if profile.recorded_minor_id and minor != profile.recorded_minor_id:
                            m.Add(minor_choices[minor] == 0)
                    if (code, term) in x:
                        m.AddImplication(x[code, term], minor_choices[minor])
            m.Add(sum(minor_choices.values()) <= 1).OnlyEnforceIf(group("ONE_MINOR"))
        for name, choice in sorted(profile.minor_choice_groups.items()):
            completed = profile.recorded_minor_id == choice.minor_id and bool(
                profile.completed_minor_courses.intersection(choice.courses)
            )
            selections = [
                x[code, term] for term in sems for code in choice.courses
                if (code, term) in x and profile.approved_minor_additions.get(term, {}).get(code) == choice.minor_id
            ]
            m.Add(sum(selections) <= (0 if completed else 1))
            if selections and not completed:
                m.Add(sum(selections) == 1).OnlyEnforceIf(group(f"PROGRAMME_MINOR_CHOICE_{name}"))
        counted = {}
        for s in sems:
            counted[s] = cands
            if overload_policy:
                approved = overload_status(profile, s)["approved_course"]
                approved_extras = profile.approved_minor_additions.get(s, {}).keys() | {approved}
                for c in cands:
                    if c not in regular and c not in approved_extras:
                        m.Add(x[c, s] == 0).OnlyEnforceIf(group(f"OVERLOAD_APPROVAL_S{s}"))
                counted[s] = [c for c in cands if c in regular or c not in approved_extras]
        tot_cap = rules.get("max_total_credits_per_sem", DEFAULT_RULES["max_total_credits_per_sem"])
        hrs_cap = rules.get("max_contact_hours_per_sem", DEFAULT_RULES["max_contact_hours_per_sem"])
        planned_or_deferred = set(cands) | recovery.affected.keys() | summer_repeats.keys()
        if rules.get("planned_load_only"):
            planned_or_deferred = set(kg.courses)
        for s in sems:
            fx_cr, fx_hr = fixed_load(kg, profile.completed_courses, s, planned_or_deferred)
            exempt_repeats = recovery.cap_exempt_repeats(profile, s)
            load_courses = [c for c in counted[s] if c not in exempt_repeats]
            # a core course the programme puts here stays fixed load here while the plan leaves it out
            home = [c for c in cands if kg.courses[c].course_type == "Core" and kg.courses[c].semester == s
                    and c not in recovery.affected and not rules.get("planned_load_only")]
            left = {c: 1 - sum(x[c, t] for t in sems) for c in home}
            if tot_cap is not None:  # ordinance 8.4(b), fixed load counted; EAA is outside credit totals
                tenths = sum(
                    0 if kg.courses[c].course_type == "EAA" else round(kg.courses[c].credits * 10) * x[c, s]
                    for c in load_courses
                )
                tenths += sum(
                    0 if kg.courses[c].course_type == "EAA" else round(kg.courses[c].credits * 10) * left[c]
                    for c in home
                )
                m.Add(tenths + round(fx_cr * 10) <= round(tot_cap * 10)).OnlyEnforceIf(group(f"TOTAL_CREDIT_CAP_S{s}"))
            if hrs_cap is not None:
                tenths = sum(
                    0 if profile.junior_batch_exams.get(c) == "exam_only" or kg.courses[c].course_type == "EAA"
                    else round(kg.courses[c].weekly_workload_hrs * 10) * x[c, s]
                    for c in load_courses
                )
                tenths += sum(round(kg.courses[c].weekly_workload_hrs * 10) * left[c] for c in home)
                m.Add(tenths + round(fx_hr * 10) <= round(hrs_cap * 10)).OnlyEnforceIf(group(f"CONTACT_HOURS_CAP_S{s}"))
        slots: dict[str, list[str]] = {}
        for c in cands:
            slot = kg.courses[c].elective_slot or online_slots.get(c)
            if slot and c not in dd_improvements:
                slots.setdefault(slot, []).append(c)
        for slot, cs in sorted(slots.items()):  # one course per DE slot, counting one the student already completed
            used = sum(1 for k in profile.completed_courses.keys() | summer_repeats.keys()
                       if k in kg.courses and (kg.courses[k].elective_slot or online_slots.get(k)) == slot)
            m.Add(sum(x[c, s] for c in cs for s in sems) <= max(0, 1 - used)).OnlyEnforceIf(group(f"ONE_PER_SLOT_{slot}"))
        institute_pairs = {tuple(sorted(pair)) for pair in kg.mutex}
        student_pairs = {tuple(sorted(pair)) for pair in profile.mutex_course_pairs}
        for a, b in sorted(institute_pairs | student_pairs):
            if a in cands and b in cands:
                preference = rules.get("prefer_programme") and (a, b) not in institute_pairs
                g = group(course_pair_group((a, b), preference=preference))
                for s in sems:
                    m.Add(x[a, s] + x[b, s] <= 1).OnlyEnforceIf(g)
        for r in requests:
            g = group(r.group)
            if r.course in cands and r.semester in sems:
                m.Add(x[r.course, r.semester] == 1).OnlyEnforceIf(g)
            else:
                m.AddBoolOr([]).OnlyEnforceIf(g)  # impossible on its own: course or semester not plannable

        unmet = set(unmet_targets(goal, states, profile))
        value = {}
        for c in cands:
            v = sum(goal.weights.get(k, 1.0) * d for k, d in kg.courses[c].teaches.items() if k in unmet)
            v += 1.0 if c in goal.courses else 0.0
            value[c] = int(round(v * SCALE))
        self.value = value
        n = len(sems)
        # most coverage first; then earlier semesters; ties broken by course code order
        m.Maximize(
            sum((value[c] * (n + 1) * 10 - (s - sems[0]) * 10 - i) * x[c, s] for i, c in enumerate(cands) for s in sems)
        )

    def solve(self, active: list[str], first: bool = False) -> tuple[bool, cp_model.CpSolver]:
        """first=True stops at the first feasible plan: enough to tell feasible from not (the MUS search)."""
        self.m.ClearAssumptions()
        for name, lit in self.groups.items():
            if name not in active:
                continue
            self.m.AddAssumption(lit)
        solver = cp_model.CpSolver()
        solver.parameters.num_workers = 1
        solver.parameters.random_seed = 0
        solver.parameters.max_deterministic_time = 5.0
        solver.parameters.stop_after_first_solution = first
        st = solver.Solve(self.m)
        if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return True, solver
        if st == cp_model.INFEASIBLE:
            return False, solver
        if st == cp_model.UNKNOWN:
            raise RuntimeError("The planner reached its search limit before it could verify a schedule.")
        raise RuntimeError(f"The planner could not validate its scheduling model ({solver.StatusName(st)}).")

    def plan(self, solver) -> dict[int, list[str]]:
        return {s: sorted(c for c in self.cands if solver.Value(self.x[c, s])) for s in self.sems}


def mus(model: _Model, active: list[str]) -> list[str]:
    """Deletion filter: drop each group in turn; keep it only if the rest become feasible without it."""
    core = list(active)
    for g in list(active):
        trial = [x for x in core if x != g]
        ok, _ = model.solve(trial, first=True)
        if not ok:
            core = trial
    return sorted(core)


def solve_macro(
    profile: StudentProfile,
    goal: Goal,
    kg: KnowledgeGraph,
    states: dict[str, SkillKTState],
    requests: list[Request] | None = None,
    rules: dict | None = None,
) -> MacroResult:
    recovery = Recovery(profile, kg)
    requests = requests or []
    rules = {**DEFAULT_RULES, **(rules or {})}
    summer_repeats = recovery.summer_repeats(profile, kg)
    supplementary = recovery.supplementary_exams(profile, kg)
    result = _solve_macro(profile, goal, kg, states, requests, rules, recovery, summer_repeats)
    if not recovery.pending:
        return result

    terms = {code: sem for sem, codes in result.semesters.items() for code in codes}
    regular = sorted(recovery.pending - summer_repeats.keys())
    result.programme["backlog_recovery"] = {
        "summer": summer_repeats,
        "supplementary": supplementary,
        "regular": {code: terms.get(code) for code in regular},
        "regular_timing": {
            code: "timetable" if kg.courses[code].offered_semesters is not None else "catalogue_pattern"
            for code in regular
        },
        "conditional_courses": recovery.conditional_courses(result.semesters),
        "junior_batch_exams": {
            code: mode for code, mode in sorted(profile.junior_batch_exams.items())
            if code in recovery.pending
        },
    }
    return result


def _solve_macro(profile, goal, kg, states, requests, rules, recovery, summer_repeats) -> MacroResult:
    req = requirements(profile, kg, recovery)
    cands, excluded = candidates(profile, goal, kg, states, requests, req, recovery, summer_repeats)
    model = _Model(profile, goal, kg, states, cands, requests, rules, req, recovery, summer_repeats)
    all_groups = sorted(model.groups)
    ok, solver = model.solve(all_groups)
    conflict, dropped = [], []
    blocking_rules = {}
    active = list(all_groups)
    if not ok and not rules.get("prefer_programme"):
        # programme requirements first: keep each one that still fits, in course order (fast feasibility checks)
        prog = sorted((g for g in all_groups if g.startswith("PROGRAMME_")),
                      key=lambda g: g.startswith("PROGRAMME_DD_IMPROVEMENT_"))
        prog.extend(sorted({r.group for r in requests if r.course in recovery.dd_improvements}))
        base = [g for g in all_groups if g not in prog]
        if prog and model.solve(base, first=True)[0]:
            keep = []
            for g in prog:
                if model.solve(base + keep + [g], first=True)[0]:
                    keep.append(g)
                else:
                    dropped.append(g)
                    if g.startswith(("PROGRAMME_CORE_", "PROGRAMME_BACKLOG_", "PROGRAMME_SLOT_",
                                     "PROGRAMME_DD_IMPROVEMENT_")):
                        blocking_rules[g] = mus(model, base + keep + [g])
            active = base + keep
            conflict = sorted(dropped)
            ok, solver = model.solve(active)
    while not ok:
        # then the student's requests: drop one in the conflict at a time; a rule of the institute is never dropped
        core = mus(model, active)
        conflict = sorted(set(conflict) | set(core))
        drop = [g for g in core if g.startswith("USER_PLACE_")] or [g for g in core if g.startswith("USER_")]
        if not drop:
            drop = [g for g in core if g.startswith("PROGRAMME_DD_IMPROVEMENT_")]
        if not drop and rules.get("prefer_programme"):
            drop = [g for g in core if g.startswith("PROGRAMME_MINOR_CHOICE_")]
        if not drop and rules.get("prefer_programme") and "PROGRAMME_ECON_ELECTIVES" in core:
            drop = ["PROGRAMME_ECON_ELECTIVES"]
        if not drop and rules.get("prefer_programme"):
            drop = [g for g in core if g.startswith("PROGRAMME_SLOT_")]
        if not drop:
            drop = [g for g in core if g.startswith("PROGRAMME_")]
        if not drop:
            raise RuntimeError(f"rules alone are infeasible: {core}")
        active.remove(drop[0])
        dropped.append(drop[0])
        blocking_rules[drop[0]] = core
        ok, solver = model.solve(active)
    for r in requests:  # name why a request was impossible on its own
        if r.course not in cands:
            reason = excluded.get(r.course, "UNKNOWN_COURSE")
            if r.course in summer_repeats:
                reason = f"repeats in summer after semester {summer_repeats[r.course]}"
            conflict = sorted(set(conflict) | {f"{r.course}: {reason}"})
    plan = model.plan(solver)
    covered = {k for cs in plan.values() for c in cs for k in kg.courses[c].teaches}
    self_paced = [t for t in unmet_targets(goal, states, profile) if t not in covered]
    status = "OK" if not conflict else "INFEASIBLE_RELAXED"
    prog = _programme_report(model, plan, excluded, blocking_rules, kg, summer_repeats, profile, rules)
    return MacroResult(status, plan, excluded, self_paced, conflict, [d for d in dropped if d.startswith("USER_")], prog)


def _requirement_conflict(group, blocking_rules, rules):
    """Describe the constraints that prevented a requirement from fitting."""
    labels = {
        "CURRENT_REGISTRATION_LOCK": "the current semester's fixed registration",
        "SEM7_INTERNSHIP": "the semester 7 internship rule",
        "ONE_MINOR": "the one-minor limit",
        "GRADUATION_CREDITS": "the graduation credit requirement",
    }
    prefixes = {
        "TOTAL_CREDIT_CAP_S": lambda term: f"the {rules['max_total_credits_per_sem']:g}-credit cap in semester {term}",
        "CONTACT_HOURS_CAP_S": lambda term: f"the {rules['max_contact_hours_per_sem']:g}-contact-hour cap in semester {term}",
        "OFFERED_": lambda code: f"the allowed semesters for {code}",
        "PREREQ_": lambda pair: f"the prerequisite requiring {pair.replace('_BEFORE_', ' before ')}",
        "OVERLOAD_APPROVAL_S": lambda term: f"the overload approval rule in semester {term}",
        "MUTEX_": lambda pair: f"the rule that keeps {pair.replace('_', ' and ', 1)} apart",
        "PROGRAMME_CORE_": lambda code: f"compulsory course {code}",
        "PROGRAMME_BACKLOG_": lambda code: f"required repeat {code}",
        "PROGRAMME_SLOT_": lambda slot: f"required slot {slot}",
    }
    reasons = []
    for rule in blocking_rules.get(group, ()):
        if rule == group:
            continue
        reason = labels.get(rule) or next(
            (describe(rule.removeprefix(prefix)) for prefix, describe in prefixes.items() if rule.startswith(prefix)),
            rule,
        )
        reasons.append(reason)
    return ", ".join(reasons)


def _programme_report(model: _Model, plan, excluded, blocking_rules, kg, summer_repeats, profile=None, rules=None) -> dict:
    """How the plan meets the programme: each slot's pick and why, and anything required that could not be placed."""
    req = model.req
    if not (req.cores or req.slots or req.backlog_cores or req.missed_slots or model.recovery.pending
            or model.recovery.dd_improvements
            or model.econ_pool is not None):
        return {}
    placed = {c for cs in plan.values() for c in cs}
    recovered = placed | summer_repeats.keys()
    for slot in model.recovery.pending_elective_slots:
        opts = kg.slots().get(slot, ())
        if recovered & set(opts):
            recovered |= set(opts)
    unresolved = model.recovery.pending - recovered
    not_placed = {}
    for code in sorted(model.recovery.dd_improvements - placed):
        reason = _requirement_conflict(f"PROGRAMME_DD_IMPROVEMENT_{code}", blocking_rules, rules)
        not_placed[code] = excluded.get(code) or (
            "no regular offering within the planning horizon" if model.offerings.get(code) == []
            else f"The DD improvement could not fit alongside {reason}." if reason
            else "the DD improvement could not fit alongside programme requirements"
        )
    for c in sorted(set(req.cores) | model.recovery.pending):
        if c not in recovered:
            g = f"PROGRAMME_BACKLOG_{c}" if c in model.recovery.pending else f"PROGRAMME_CORE_{c}"
            blockers = model.recovery.affected.get(c, set()) & unresolved
            if blockers:
                not_placed[c] = f"blocked by unscheduled backlog: {', '.join(sorted(blockers))}"
            elif c in model.offerings and not model.offerings[c]:
                if c in model.recovery.pending:
                    not_placed[c] = "no available summer recovery or confirmed regular offering"
                else:
                    not_placed[c] = "no regular offering within the planning horizon"
            elif c in model.blocked:
                not_placed[c] = model.blocked[c]
            else:
                reason = _requirement_conflict(g, blocking_rules, rules)
                not_placed[c] = (f"This course is still required. The planner could not fit it under {reason}."
                                 if reason else excluded.get(c, "This course is still required. No placement fits."))
    slots = {}
    for slot, opts in req.slots.items():
        pick = [c for c in opts if c in placed]
        if pick:
            fits = model.value.get(pick[0], 0) > 0
            slots[slot] = {"course": pick[0], "pick": "goal fit" if fits else "no goal signal: first option"}
        elif summer_repeats.keys() & set(opts):
            continue
        elif all(excluded.get(o) == "REJECTED_BY_STUDENT" for o in opts):
            not_placed[slot] = "ALL_OPTIONS_REJECTED"
        elif all(model.recovery.affected.get(o, set()) & unresolved for o in opts):
            blockers = set().union(*(model.recovery.affected[o] for o in opts)) & unresolved
            not_placed[slot] = f"blocked by unscheduled backlog: {', '.join(sorted(blockers))}"
        elif slot in model.blocked:
            not_placed[slot] = model.blocked[slot]
        else:
            reason = _requirement_conflict(f"PROGRAMME_SLOT_{slot}", blocking_rules, rules)
            not_placed[slot] = (f"This slot is still required. No eligible option fits under {reason}."
                                if reason else "This slot is still required. No eligible option can be scheduled.")
    tentative = (
        sorted(c for c in placed if c in kg.courses and _is_tentative_elective(kg.courses[c], profile))
        if profile is not None else []
    )
    out = {
        "required": sorted(req.cores),
        "slots": slots,
        "not_placed": not_placed,
        "backlog_cores": req.backlog_cores,
        "missed_slots": req.missed_slots,
    }
    load_warnings = {}
    if profile is not None:
        planned_anywhere = {c for cs in plan.values() for c in cs}
        for s, cs in sorted(plan.items()):
            if not cs:
                continue
            approved_minor = profile.approved_minor_additions.get(s, {})
            approved_overload = profile.approved_overloads.get(s)
            normal_courses = [c for c in cs if c not in approved_minor and c != approved_overload
                              and c not in model.recovery.dd_improvements]
            if not normal_courses:
                continue
            fx_cr = 0.0 if (rules or {}).get("planned_load_only") else fixed_load(
                kg, profile.completed_courses, s,
                planned_anywhere | model.recovery.affected.keys() | summer_repeats.keys(),
            )[0]
            normal_credits = fx_cr + sum(
                0.0 if kg.courses[c].course_type == "EAA" else kg.courses[c].credits
                for c in normal_courses if c in kg.courses
            )
            if normal_credits < MIN_CREDITS_PER_SEM:
                load_warnings[s] = (
                    f"Normal registration load is {normal_credits:g} credits, below the normal "
                    f"{MIN_CREDITS_PER_SEM:g}-credit minimum."
                )
    if tentative:
        out["tentative_electives"] = tentative
    if load_warnings:
        out["load_warnings"] = load_warnings
    if profile is not None:
        if model.econ_pool is not None:
            completed = profile.completed_courses.keys() & model.econ_pool
            planned = {
                c for term in ECON_ELECTIVE_TERMS for c in plan.get(profile.elapsed_term(term), ())
                if c in model.econ_pool and c not in profile.approved_minor_additions.get(term, {})
            }
            remaining = max(0, ECON_ELECTIVE_MIN_COURSES - len(completed | planned))
            out["economics_electives"] = {
                "track": profile.econ_specialization_track,
                "required": ECON_ELECTIVE_MIN_COURSES,
                "completed": sorted(completed),
                "planned": sorted(planned),
                "remaining": remaining,
            }
            if remaining:
                not_placed["economics_electives"] = f"{remaining} qualifying Economics electives could not be scheduled"
        sixth, seventh = profile.elapsed_term(6), profile.elapsed_term(7)
        if (sixth in plan or seventh in plan) and not profile.summer_internship_completed:
            out["summer_internship"] = {
                "timing": f"between semesters {sixth} and {seventh}",
                "duration_note": "at least 60 days (8 weeks); exact days vs weeks needs clarification",
            }
        if profile.approved_sem7_internship:
            out["sem7_internship"] = {
                "online_electives": [c for c in plan.get(seventh, []) if c in profile.internship_online_slots],
                "remaining_courses_terms": {
                    c: s for s, cs in sorted(plan.items()) for c in cs
                    if s != seventh and c in kg.courses and kg.courses[c].semester == 7
                },
            }
        req_credits = (
            profile.required_graduation_credits
            if profile.required_graduation_credits is not None
            else programme_total_credits(profile.programme)
        )
        earned_major = sum(
            kg.courses[c].credits for c in profile.completed_courses
            if c in kg.courses and kg.courses[c].course_type != "EAA"
        )
        planned_major = sum(
            kg.courses[c].credits
            for s, cs in plan.items() for c in cs
            if c in kg.courses and kg.courses[c].course_type != "EAA"
            and c not in profile.completed_courses
            and c not in profile.approved_minor_additions.get(s, {})
        )
        eaa_pending = sorted(
            c.code for c in kg.courses.values()
            if c.course_type == "EAA" and c.code not in profile.completed_courses and c.code not in placed
        )
        grad = {
            "required_credits": req_credits,
            "earned_and_planned_major_credits": round(earned_major + planned_major, 2),
            "credits_met": (earned_major + planned_major >= req_credits) if req_credits is not None else None,
            "non_credit_pending": eaa_pending,
        }
        if req_credits == 168.0:
            grad["credit_discrepancy_note"] = "Published curriculum requires 168 credits (O §7.2 cites 166–167)."
        rec = profile.academic_records
        clearance_pending = []
        if rec.dues_cleared is False:
            clearance_pending.append("dues clearance")
        if rec.disciplinary_resolved is False:
            clearance_pending.append("disciplinary resolution")
        if rec.board_approved is False:
            clearance_pending.append("Board approval")
        if clearance_pending:
            grad["clearance_pending"] = clearance_pending
        out["graduation"] = grad

        pending_records = []
        if rec.registration_cleared is False:
            pending_records.append("registration clearance pending (Faculty Advisor / dues / advances)")
        if rec.add_drop_open is False:
            pending_records.append("add/drop deadline closed; changes require advisor concurrence")
        if rec.attendance_debarred_courses:
            pending_records.append(
                f"attendance below 75% (debarred): {', '.join(sorted(rec.attendance_debarred_courses))}"
            )
        if rec.pending_grade_changes:
            pending_records.append(
                f"pending grade conversion or unrecorded supplementary pass: {', '.join(sorted(rec.pending_grade_changes))}"
            )
        if profile.cgpa_known and profile.cgpa < MIN_CPI and rec.dapc_iapc_continuation_approved is not True:
            pending_records.append("CPI below 5.00: DAPC recommendation and IAPC approval pending")
        if pending_records or clearance_pending:
            out["academic_records"] = {
                "pending": pending_records + [f"graduation {item} pending" for item in clearance_pending],
                "conditional_courses": model.recovery.conditional_courses(plan),
            }
    return out
