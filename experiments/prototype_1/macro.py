"""Module 9: the multi-semester course solver (CP-SAT), with minimal conflicts for impossible requests.

Every hard rule is a named group guarded by an assumption literal. When a student's request makes
the model infeasible, a deletion filter over those groups finds a minimal unsatisfiable subset
(MUS), and the closest valid plan drops only the student requests in it.
Deterministic: one worker, fixed seed, fixed time limit in deterministic units.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from experiments.prototype_1.backlog import Recovery
from experiments.prototype_1.graph import Goal, KnowledgeGraph, fixed_load
from experiments.prototype_1.ordinance import overload_status
from experiments.prototype_1.rules import DEFAULT_RULES
from experiments.prototype_1.schemas import SkillKTState, StudentProfile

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
        if c.semester <= last and (c.semester >= cur or c.code in affected):
            r.cores.append(c.code)
        elif c.semester < cur:
            r.backlog_cores.append(c.code)
    for slot, opts in sorted(kg.slots().items()):
        if any(o in done for o in opts):
            continue
        sem = kg.courses[opts[0]].semester
        if sem is None:
            continue
        if sem <= last and (sem >= cur or any(code in affected for code in opts)):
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


def semester_offerings(course, profile, recovery, rules) -> list[int]:
    terms = recovery.regular_offerings(course, profile)
    if (rules.get("keep_curriculum_terms") and course.semester is not None
            and course.code not in recovery.pending and course.code not in recovery.affected):
        return [term for term in terms if term == course.semester]
    return terms


def course_pair_group(pair, *, preference: bool = False) -> str:
    a, b = sorted(pair)
    return f"{'USER_' if preference else ''}MUTEX_{a}_{b}"


def unmet_targets(goal: Goal, states: dict[str, SkillKTState], profile: StudentProfile) -> list[str]:
    return sorted(
        t for t in goal.targets if not states[t].proficiency_demonstrated and t not in profile.locked_out_nodes
    )


def candidates(
    profile: StudentProfile, goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], requests: list[Request],
    req: Requirements | None = None, recovery: Recovery | None = None, summer_repeats: dict[str, int] | None = None,
) -> tuple[list[str], dict[str, str]]:
    recovery = recovery or Recovery(profile, kg)
    req = req or requirements(profile, kg, recovery)
    summer_repeats = summer_repeats or {}
    unmet = set(unmet_targets(goal, states, profile))
    # courses that serve the goal or were asked for, and everything they need first: a prerequisite
    # that teaches nothing the goal wants still has to be plannable, or the course behind it is lost
    considered: set[str] = set()
    todo = [r.course for r in requests] + list(goal.courses)
    todo += [code for code, c in kg.courses.items() if unmet & set(c.teaches)]
    todo += sorted(req.courses | recovery.pending)  # the programme's own, whatever the goal
    todo += list(profile.approved_overloads.values())
    todo += [code for codes in profile.approved_minor_additions.values() for code in codes]
    while todo:
        c = todo.pop()
        if c in considered or c not in kg.courses:
            continue
        considered.add(c)
        todo += sorted(recovery.prerequisites[c])
    cands, excluded = [], {}
    required = set(req.cores) | set(req.backlog_cores) | recovery.pending
    for code in sorted(considered):
        c = kg.courses[code]
        if code in profile.completed_courses or code in profile.completed_minor_courses or code in summer_repeats:
            continue
        if code in profile.locked_out_nodes and code not in required:
            excluded[code] = "REJECTED_BY_STUDENT"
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
                if p not in profile.completed_courses and p not in summer_repeats and p not in cands:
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
        recovery_courses = recovery.pending | recovery.affected.keys()
        self.offerings = {
            c: semester_offerings(kg.courses[c], profile, recovery, rules)
            for c in cands if (rules.get("keep_curriculum_terms") or c in recovery_courses
                               or kg.courses[c].offered_semesters is not None)
        }
        own = req.courses  # the programme's courses: not extras, so the extra-credit and open-elective caps skip them

        def group(name):
            lit = self.groups.get(name)
            if lit is None:
                lit = self.groups[name] = m.NewBoolVar(name)
            return lit

        self.blocked: dict[str, str] = {}
        for c in sorted(recovery.pending - summer_repeats.keys()):
            if c in cands:
                m.Add(sum(x[c, s] for s in sems) == 1).OnlyEnforceIf(group(f"PROGRAMME_BACKLOG_{c}"))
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

        for c in cands:
            m.Add(sum(x[c, s] for s in sems) <= 1)
            course = kg.courses[c]
            g = group(f"OFFERED_{c}")
            for s in sems:
                offered = (s in self.offerings[c] if c in self.offerings
                           else allowed_in(course, s, profile.current_semester))
                if not offered:
                    m.Add(x[c, s] == 0).OnlyEnforceIf(g)
            for p in sorted(recovery.prerequisites[c]):
                if p in profile.completed_courses:
                    continue
                g = group(f"PREREQ_{p}_BEFORE_{c}")
                for s in sems:
                    if p in summer_repeats:
                        if s <= summer_repeats[p]:
                            m.Add(x[c, s] == 0).OnlyEnforceIf(g)
                    else:
                        m.Add(sum(x[p, t] for t in sems if t < s) >= 1).OnlyEnforceIf([g, x[c, s]])
        overload_policy = rules.get("course_overload") and kg.follows_programme(profile.programme)
        # Retaking a missed requirement is handled by the backlog rules.
        regular = own | set(req.backlog_cores) | recovery.pending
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
        cap = rules.get("max_credits_per_sem", DEFAULT_RULES["max_credits_per_sem"])
        for s in sems:
            limit = profile.next_sem_credit_headroom if s == profile.current_semester else cap
            if limit is None:  # no institute cap set (real-data path until the ordinances are added)
                continue
            # extra credits only: the programme's own courses do not use the headroom
            tenths = sum(round(kg.courses[c].credits * 10) * x[c, s] for c in counted[s] if c not in own)
            m.Add(tenths <= round(limit * 10)).OnlyEnforceIf(group(f"CREDIT_CAP_S{s}"))
        tot_cap = rules.get("max_total_credits_per_sem", DEFAULT_RULES["max_total_credits_per_sem"])
        hrs_cap = rules.get("max_contact_hours_per_sem", DEFAULT_RULES["max_contact_hours_per_sem"])
        planned_or_deferred = set(cands) | recovery.affected.keys() | summer_repeats.keys()
        if rules.get("planned_load_only"):
            planned_or_deferred = set(kg.courses)
        preference_penalties = []
        for s in sems:
            fx_cr, fx_hr = fixed_load(kg, profile.completed_courses, s, planned_or_deferred)
            exempt_repeats = recovery.pending.intersection(profile.approved_backlog_cap_exemptions.get(s, ()))
            load_courses = [c for c in counted[s] if c not in exempt_repeats]
            # a core course the programme puts here stays fixed load here while the plan leaves it out
            home = [c for c in cands if kg.courses[c].course_type == "Core" and kg.courses[c].semester == s
                    and c not in recovery.affected and not rules.get("planned_load_only")]
            left = {c: 1 - sum(x[c, t] for t in sems) for c in home}
            if tot_cap is not None:  # ordinance 8.4(b), fixed load counted
                tenths = sum(round(kg.courses[c].credits * 10) * x[c, s] for c in load_courses)
                tenths += sum(round(kg.courses[c].credits * 10) * left[c] for c in home)
                m.Add(tenths + round(fx_cr * 10) <= round(tot_cap * 10)).OnlyEnforceIf(group(f"TOTAL_CREDIT_CAP_S{s}"))
            if hrs_cap is not None:
                tenths = sum(round(kg.courses[c].weekly_workload_hrs * 10) * x[c, s] for c in load_courses)
                tenths += sum(round(kg.courses[c].weekly_workload_hrs * 10) * left[c] for c in home)
                m.Add(tenths + round(fx_hr * 10) <= round(hrs_cap * 10)).OnlyEnforceIf(group(f"CONTACT_HOURS_CAP_S{s}"))
            preferences = rules.get("current_term_load_preference", {})
            if s == profile.current_semester:
                for name, attribute, fixed in (
                    ("credits", "credits", fx_cr), ("contact_hours", "weekly_workload_hrs", fx_hr),
                ):
                    target = preferences.get(name)
                    if target is None:
                        continue
                    weights = {c: round(getattr(kg.courses[c], attribute) * 10) for c in load_courses + home}
                    load = sum(weights[c] * x[c, s] for c in load_courses)
                    load += sum(weights[c] * left[c] for c in home) + round(fixed * 10)
                    excess = m.NewIntVar(0, sum(weights.values()) * 2 + round(fixed * 10), f"preferred_{name}_{s}")
                    m.Add(excess >= load - round(target * 10))
                    preference_penalties.append(excess)
        if profile.remaining_open_electives is not None:
            electives = [c for c in cands if kg.courses[c].course_type == "Open_Elective"
                         and c not in own and not (c in recovery.pending and kg.courses[c].elective_slot)]
            m.Add(sum(x[c, s] for c in electives for s in sems) <= profile.remaining_open_electives).OnlyEnforceIf(
                group("OPEN_ELECTIVE_SLOTS")
            )
        slots: dict[str, list[str]] = {}
        for c in cands:
            if kg.courses[c].elective_slot:
                slots.setdefault(kg.courses[c].elective_slot, []).append(c)
        for slot, cs in sorted(slots.items()):  # one course per DE slot, counting one the student already completed
            used = sum(1 for k in profile.completed_courses.keys() | summer_repeats.keys()
                       if k in kg.courses and kg.courses[k].elective_slot == slot)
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
            - sum(preference_penalties)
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
        return st in (cp_model.OPTIMAL, cp_model.FEASIBLE), solver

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
    result = _solve_macro(profile, goal, kg, states, requests, rules, recovery, summer_repeats)
    if not recovery.pending:
        return result

    terms = {code: sem for sem, codes in result.semesters.items() for code in codes}
    regular = sorted(recovery.pending - summer_repeats.keys())
    result.programme["backlog_recovery"] = {
        "summer": summer_repeats,
        "regular": {code: terms.get(code) for code in regular},
        "regular_timing": {
            code: "timetable" if kg.courses[code].offered_semesters is not None else "catalogue_pattern"
            for code in regular
        },
        "conditional_courses": recovery.conditional_courses(result.semesters),
    }
    return result


def _solve_macro(profile, goal, kg, states, requests, rules, recovery, summer_repeats) -> MacroResult:
    req = requirements(profile, kg, recovery)
    cands, excluded = candidates(profile, goal, kg, states, requests, req, recovery, summer_repeats)
    model = _Model(profile, goal, kg, states, cands, requests, rules, req, recovery, summer_repeats)
    all_groups = sorted(model.groups)
    ok, solver = model.solve(all_groups)
    conflict, dropped = [], []
    active = list(all_groups)
    if not ok and not rules.get("prefer_programme"):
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
        drop = [g for g in core if g.startswith("USER_PLACE_")] or [g for g in core if g.startswith("USER_")]
        if not drop and rules.get("prefer_programme"):
            drop = [g for g in core if g.startswith("PROGRAMME_MINOR_CHOICE_")]
        if not drop and rules.get("prefer_programme"):
            drop = [g for g in core if g.startswith("PROGRAMME_SLOT_")]
        if not drop:
            drop = [g for g in core if g.startswith("PROGRAMME_")]
        if not drop:
            raise RuntimeError(f"rules alone are infeasible: {core}")
        active.remove(drop[0])
        dropped.append(drop[0])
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
    prog = _programme_report(model, plan, excluded, dropped, kg, summer_repeats)
    return MacroResult(status, plan, excluded, self_paced, conflict, [d for d in dropped if d.startswith("USER_")], prog)


def _programme_report(model: _Model, plan, excluded, dropped, kg, summer_repeats) -> dict:
    """How the plan meets the programme: each slot's pick and why, and anything required that could not be placed."""
    req = model.req
    if not (req.cores or req.slots or req.backlog_cores or req.missed_slots or model.recovery.pending):
        return {}
    placed = {c for cs in plan.values() for c in cs}
    recovered = placed | summer_repeats.keys()
    unresolved = model.recovery.pending - recovered
    not_placed = {}
    for c in sorted(set(req.cores) | model.recovery.pending):
        if c not in recovered:
            g = f"PROGRAMME_BACKLOG_{c}" if c in model.recovery.pending else f"PROGRAMME_CORE_{c}"
            blockers = model.recovery.affected.get(c, set()) & unresolved
            if blockers:
                not_placed[c] = f"blocked by unscheduled backlog: {', '.join(sorted(blockers))}"
            elif c in model.offerings and not model.offerings[c]:
                if c in model.recovery.pending:
                    retake_term = model.recovery.failed[c] + 2
                    not_placed[c] = f"no available summer repeat or regular repeat in semester {retake_term}"
                else:
                    not_placed[c] = "no regular offering within the planning horizon"
            elif c in model.blocked:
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
        elif summer_repeats.keys() & set(opts):
            continue
        elif all(excluded.get(o) == "REJECTED_BY_STUDENT" for o in opts):
            not_placed[slot] = "ALL_OPTIONS_REJECTED"
        elif all(model.recovery.affected.get(o, set()) & unresolved for o in opts):
            blockers = set().union(*(model.recovery.affected[o] for o in opts)) & unresolved
            not_placed[slot] = f"blocked by unscheduled backlog: {', '.join(sorted(blockers))}"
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
