"""Module 9: the multi-semester course solver (CP-SAT), with minimal conflicts for impossible requests.

Every hard rule is a named group guarded by an assumption literal. When a student's request makes
the model infeasible, a deletion filter over those groups finds a minimal unsatisfiable subset
(MUS), and the closest valid plan drops only the student requests in it.
Deterministic: one worker, fixed seed, fixed time limit in deterministic units.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from experiments.prototype_1_3 import transcript_rules
from experiments.prototype_1_3.graph import Course, Goal, KnowledgeGraph, fixed_load
from experiments.prototype_1_3.rules import DEFAULT_RULES
from experiments.prototype_1_3.schemas import CgpaAsk, CgpaGate, SkillKTState, StudentProfile

SCALE = 100


class RulesInfeasible(RuntimeError):
    def __init__(self, rules: list[str]) -> None:
        super().__init__(f"rules alone are infeasible: {rules}")
        self.rules = rules


class PlanningTimeout(RuntimeError):
    pass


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


def requirements(profile: StudentProfile, kg: KnowledgeGraph) -> Requirements:
    """Compulsory courses and elective slots are forced only from the current semester on. Earlier ones a student
    missed are reported (backlog_cores, missed_slots), not forced: they may be retaken, but the planner does not
    assume when."""
    if not kg.follows_programme(profile.programme):
        return Requirements()
    cur, last, done = profile.current_semester, profile.last_semester, profile.completed_courses
    r = Requirements()
    for c in sorted(kg.courses.values(), key=lambda c: c.code):
        if c.course_type != "Core" or c.semester is None or c.code in done:
            continue
        if cur <= c.semester <= last:
            r.cores.append(c.code)
        elif c.semester < cur:
            r.backlog_cores.append(c.code)
    for slot, opts in sorted(kg.slots().items()):
        if any(o in done for o in opts):
            continue
        sem = kg.courses[opts[0]].semester
        if sem is None:
            continue
        if cur <= sem <= last:
            r.slots[slot] = opts
        elif sem < cur:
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


def cgpa_exclusion(profile: StudentProfile, course: Course) -> str | None:
    minimum = course.min_cgpa
    if not profile.cgpa_known:
        return f"CGPA_UNKNOWN (min_cgpa {minimum})" if minimum > 0 else None
    if profile.cgpa < minimum:
        return f"CGPA_BELOW_MIN ({profile.cgpa} < {minimum})"
    return None


def cgpa_question(courses: list[CgpaGate]) -> CgpaAsk:
    return {"field": "cgpa", "question": "I don't have your CGPA yet. Add it?", "courses": courses}


def cgpa_ask(profile: StudentProfile, kg: KnowledgeGraph, excluded: dict[str, str]) -> CgpaAsk | None:
    """Ask once for the missing profile field when a considered course runs within the plan horizon."""
    if profile.cgpa_known:
        return None
    terms = semesters(profile)
    courses: list[CgpaGate] = []
    for code, reason in sorted(excluded.items()):
        if not reason.startswith("CGPA_UNKNOWN ("):
            continue
        course = kg.courses.get(code)
        if course and course.min_cgpa > 0 and any(allowed_in(course, term, profile.current_semester) for term in terms):
            courses.append({"course": code, "min_cgpa": course.min_cgpa})
    return cgpa_question(courses) if courses else None


def unmet_targets(goal: Goal, states: dict[str, SkillKTState], profile: StudentProfile) -> list[str]:
    return sorted(
        t for t in goal.targets if not states[t].proficiency_demonstrated and t not in profile.locked_out_nodes
    )


def candidates(
    profile: StudentProfile, goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], requests: list[Request]
) -> tuple[list[str], dict[str, str]]:
    unmet = set(unmet_targets(goal, states, profile))
    # courses that serve the goal or were asked for, and everything they need first: a prerequisite
    # that teaches nothing the goal wants still has to be plannable, or the course behind it is lost
    considered: set[str] = set()
    todo = [r.course for r in requests] + list(goal.courses)
    todo += [code for code, c in kg.courses.items() if unmet & set(c.teaches)]
    todo += sorted(requirements(profile, kg).courses)  # the programme's own, whatever the goal
    todo += list(profile.registered_courses)  # this semester's registration is fixed, so always plannable
    while todo:
        c = todo.pop()
        if c in considered or c not in kg.courses:
            continue
        considered.add(c)
        todo += kg.courses[c].prereqs
    cands, excluded = [], {}
    req = requirements(profile, kg)
    compulsory = set(req.cores) | set(req.backlog_cores)  # a rejection never removes one of these
    for code in sorted(considered):
        c = kg.courses[code]
        if code in profile.completed_courses:
            continue
        if code in profile.locked_out_nodes and code not in compulsory:
            excluded[code] = "REJECTED_BY_STUDENT"
        elif (reason := cgpa_exclusion(profile, c)) is not None:
            excluded[code] = reason
        elif any(p not in profile.completed_courses and p not in kg.courses for p in c.prereqs):
            excluded[code] = "PREREQ_UNKNOWN"
        else:
            cands.append(code)
    # a course whose prerequisite is neither done nor plannable can't be planned either
    changed = True
    while changed:
        changed = False
        for code in list(cands):
            for p in kg.courses[code].prereqs:
                if p not in profile.completed_courses and p not in cands:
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
    def __init__(self, profile, goal, kg, states, cands, requests, rules):
        self.m = cp_model.CpModel()
        self.sems = semesters(profile)
        self.cands = cands
        self.x = {(c, s): self.m.NewBoolVar(f"x_{c}_{s}") for c in cands for s in self.sems}
        self.groups: dict[str, cp_model.IntVar] = {}
        m, x, sems = self.m, self.x, self.sems
        self.req = req = requirements(profile, kg)
        own = req.courses  # the programme's courses: not extras, so the extra-credit and open-elective caps skip them

        def group(name):
            lit = self.groups.get(name)
            if lit is None:
                lit = self.groups[name] = m.NewBoolVar(name)
            return lit

        self.blocked: dict[str, str] = {}
        for c in req.cores:  # every compulsory course still ahead, in its own semester
            why = blocked(c, profile, kg)
            if why:
                self.blocked[c] = why
            elif c in cands:
                m.Add(sum(x[c, s] for s in sems) == 1).OnlyEnforceIf(group(f"PROGRAMME_CORE_{c}"))
        for slot, opts in req.slots.items():  # exactly one course in every elective slot still ahead
            live = [c for c in opts if c in cands and not blocked(c, profile, kg)]
            if not live and opts:
                self.blocked[slot] = blocked(opts[0], profile, kg) or "no option can be planned"
            if live:
                m.Add(sum(x[c, s] for c in live for s in sems) == 1).OnlyEnforceIf(group(f"PROGRAMME_SLOT_{slot}"))

        # Registration lock: once the current semester's courses are registered they cannot change until it ends.
        # A hard constraint, not a group, so no relaxation can drop it; a request for this semester just fails.
        reg = set(profile.registered_courses)
        if reg:
            for c in cands:
                m.Add(x[c, profile.current_semester] == (1 if c in reg else 0))
        for c in cands:
            m.Add(sum(x[c, s] for s in sems) <= 1)
            course = kg.courses[c]
            g = group(f"OFFERED_{c}")
            for s in sems:
                if not allowed_in(course, s, profile.current_semester):
                    m.Add(x[c, s] == 0).OnlyEnforceIf(g)
            for p in course.prereqs:
                if p in profile.completed_courses:
                    continue
                g = group(f"PREREQ_{p}_BEFORE_{c}")
                for s in sems:
                    m.Add(sum(x[p, t] for t in sems if t < s) >= 1).OnlyEnforceIf([g, x[c, s]])
        cap = rules.get("max_credits_per_sem", DEFAULT_RULES["max_credits_per_sem"])
        for s in sems:
            limit = profile.next_sem_credit_headroom if s == profile.current_semester else cap
            limit = transcript_rules.extra_credit_limit(profile, limit)  # T043: no overload near the CGPA floor
            if limit is None:  # no institute cap set (real-data path until the ordinances are added)
                continue
            # extra credits only: the programme's own courses do not use the headroom
            tenths = sum(round(kg.courses[c].credits * 10) * x[c, s] for c in cands if c not in own)
            m.Add(tenths <= round(limit * 10)).OnlyEnforceIf(group(f"CREDIT_CAP_S{s}"))
        tot_cap = rules.get("max_total_credits_per_sem", DEFAULT_RULES["max_total_credits_per_sem"])
        hrs_cap = rules.get("max_contact_hours_per_sem", DEFAULT_RULES["max_contact_hours_per_sem"])
        for s in sems:
            fx_cr, fx_hr = fixed_load(kg, profile.completed_courses, s, cands)
            # a core course the programme puts here stays fixed load here while the plan leaves it out
            home = [c for c in cands if kg.courses[c].course_type == "Core" and kg.courses[c].semester == s]
            left = {c: 1 - sum(x[c, t] for t in sems) for c in home}
            if tot_cap is not None:  # ordinance 8.4(b), fixed load counted
                tenths = sum(round(kg.courses[c].credits * 10) * x[c, s] for c in cands)
                tenths += sum(round(kg.courses[c].credits * 10) * left[c] for c in home)
                m.Add(tenths + round(fx_cr * 10) <= round(tot_cap * 10)).OnlyEnforceIf(group(f"TOTAL_CREDIT_CAP_S{s}"))
            if hrs_cap is not None:
                tenths = sum(round(kg.courses[c].weekly_workload_hrs * 10) * x[c, s] for c in cands)
                tenths += sum(round(kg.courses[c].weekly_workload_hrs * 10) * left[c] for c in home)
                m.Add(tenths + round(fx_hr * 10) <= round(hrs_cap * 10)).OnlyEnforceIf(group(f"CONTACT_HOURS_CAP_S{s}"))
        electives = [c for c in cands if kg.courses[c].course_type == "Open_Elective" and c not in own]
        m.Add(sum(x[c, s] for c in electives for s in sems) <= transcript_rules.open_elective_limit(profile)).OnlyEnforceIf(
            group("OPEN_ELECTIVE_SLOTS")
        )
        slots: dict[str, list[str]] = {}
        for c in cands:
            if kg.courses[c].elective_slot:
                slots.setdefault(kg.courses[c].elective_slot, []).append(c)
        for slot, cs in sorted(slots.items()):  # one course per DE slot, counting one the student already completed
            used = sum(1 for k in profile.completed_courses if k in kg.courses and kg.courses[k].elective_slot == slot)
            m.Add(sum(x[c, s] for c in cs for s in sems) <= max(0, 1 - used)).OnlyEnforceIf(group(f"ONE_PER_SLOT_{slot}"))
        pairs = {tuple(sorted(p)) for p in list(profile.mutex_course_pairs) + kg.mutex}
        for a, b in sorted(pairs):
            if a in cands and b in cands:
                g = group(f"MUTEX_{a}_{b}")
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
            raise PlanningTimeout("the solver did not finish within its search budget")
        raise RuntimeError(f"invalid planning model: {solver.StatusName(st)}")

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
    requests = requests or []
    rules = {**DEFAULT_RULES, **(rules or {})}
    cands, excluded = candidates(profile, goal, kg, states, requests)
    model = _Model(profile, goal, kg, states, cands, requests, rules)
    all_groups = sorted(model.groups)
    ok, solver = model.solve(all_groups)
    conflict, dropped = [], []
    active = list(all_groups)
    if not ok:
        # programme requirements first: keep each one that still fits, in course order (fast feasibility checks)
        prog = [g for g in all_groups if g.startswith("PROGRAMME_")]
        base = [g for g in all_groups if g not in prog]
        if prog and model.solve(base, first=True)[0]:
            keep = []
            for g in prog:
                if model.solve(base + keep + [g], first=True)[0]:
                    keep.append(g)
                else:
                    dropped.append(g)
            active = base + keep
            conflict = sorted(dropped)
            ok, solver = model.solve(active)
    while not ok:
        # then the student's requests: drop one in the conflict at a time; a rule of the institute is never dropped
        core = mus(model, active)
        conflict = sorted(set(conflict) | set(core))
        drop = [g for g in core if g.startswith("USER_")] or [g for g in core if g.startswith("PROGRAMME_")]
        if not drop:
            raise RulesInfeasible(core)
        active.remove(drop[0])
        dropped.append(drop[0])
        ok, solver = model.solve(active)
    for r in requests:  # name why a request was impossible on its own
        if r.course not in cands:
            conflict = sorted(set(conflict) | {f"{r.course}: {excluded.get(r.course, 'UNKNOWN_COURSE')}"})
    plan = model.plan(solver)
    covered = {k for cs in plan.values() for c in cs for k in kg.courses[c].teaches}
    self_paced = [t for t in unmet_targets(goal, states, profile) if t not in covered]
    status = "OK" if not conflict else "INFEASIBLE_RELAXED"
    prog = _programme_report(model, plan, excluded, dropped, profile, kg)
    return MacroResult(status, plan, excluded, self_paced, conflict, [d for d in dropped if d.startswith("USER_")], prog)


def _programme_report(model: _Model, plan, excluded, dropped, profile, kg) -> dict:
    """How the plan meets the programme: each slot's pick and why, and anything required that could not be placed."""
    req = model.req
    if not (req.cores or req.slots or req.backlog_cores or req.missed_slots):
        return {}
    placed = {c for cs in plan.values() for c in cs}
    not_placed = {}
    for c in req.cores:
        if c not in placed:
            g = f"PROGRAMME_CORE_{c}"
            if c in model.blocked:
                not_placed[c] = model.blocked[c]
            else:
                not_placed[c] = (
                    "could not be fitted with the institute's credit, hour and prerequisite rules"
                    if g in dropped
                    else excluded.get(c, "not plannable")
                )
    slots = {}
    for slot, opts in req.slots.items():
        pick = [c for c in opts if c in placed]
        if pick:
            fits = model.value.get(pick[0], 0) > 0
            slots[slot] = {"course": pick[0], "pick": "goal fit" if fits else "no goal signal: first option"}
        elif all(o in profile.locked_out_nodes for o in opts):
            not_placed[slot] = "ALL_OPTIONS_REJECTED"
        elif slot in model.blocked:
            not_placed[slot] = model.blocked[slot]
        elif f"PROGRAMME_SLOT_{slot}" in dropped:
            not_placed[slot] = "could not be fitted with the institute's credit, hour and prerequisite rules"
        else:
            not_placed[slot] = "no option can be planned"
    return {
        "required": sorted(req.cores),
        "slots": slots,
        "not_placed": not_placed,
        "backlog_cores": req.backlog_cores,
        "missed_slots": req.missed_slots,
    }
