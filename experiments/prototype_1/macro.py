"""Module 9: the multi-semester course solver (CP-SAT), with minimal conflicts for impossible requests.

Every hard rule is a named group guarded by an assumption literal. When a student's request makes
the model infeasible, a deletion filter over those groups finds a minimal unsatisfiable subset
(MUS), and the closest valid plan drops only the student requests in it.
Deterministic: one worker, fixed seed, fixed time limit in deterministic units.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from experiments.prototype_1.graph import Goal, KnowledgeGraph, fixed_load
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
    while todo:
        c = todo.pop()
        if c in considered or c not in kg.courses:
            continue
        considered.add(c)
        todo += kg.courses[c].prereqs
    cands, excluded = [], {}
    for code in sorted(considered):
        c = kg.courses[code]
        if code in profile.completed_courses:
            continue
        if code in profile.locked_out_nodes:
            excluded[code] = "REJECTED_BY_STUDENT"
        elif profile.cgpa < c.min_cgpa:
            excluded[code] = f"CGPA_BELOW_MIN ({profile.cgpa} < {c.min_cgpa})"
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


class _Model:
    def __init__(self, profile, goal, kg, states, cands, requests, rules):
        self.m = cp_model.CpModel()
        self.sems = semesters(profile)
        self.cands = cands
        self.x = {(c, s): self.m.NewBoolVar(f"x_{c}_{s}") for c in cands for s in self.sems}
        self.groups: dict[str, cp_model.IntVar] = {}
        m, x, sems = self.m, self.x, self.sems

        def group(name):
            lit = self.groups.get(name)
            if lit is None:
                lit = self.groups[name] = m.NewBoolVar(name)
            return lit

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
            if limit is None:  # no institute cap set (real-data path until the ordinances are added)
                continue
            tenths = sum(round(kg.courses[c].credits * 10) * x[c, s] for c in cands)  # exact for half credits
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
        electives = [c for c in cands if kg.courses[c].course_type == "Open_Elective"]
        m.Add(sum(x[c, s] for c in electives for s in sems) <= profile.remaining_open_electives).OnlyEnforceIf(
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
        n = len(sems)
        # most coverage first; then earlier semesters; ties broken by course code order
        m.Maximize(
            sum((value[c] * (n + 1) * 10 - (s - sems[0]) * 10 - i) * x[c, s] for i, c in enumerate(cands) for s in sems)
        )

    def solve(self, active: list[str]) -> tuple[bool, cp_model.CpSolver]:
        self.m.ClearAssumptions()
        for name, lit in self.groups.items():
            if name not in active:
                continue
            self.m.AddAssumption(lit)
        solver = cp_model.CpSolver()
        solver.parameters.num_workers = 1
        solver.parameters.random_seed = 0
        solver.parameters.max_deterministic_time = 5.0
        st = solver.Solve(self.m)
        return st in (cp_model.OPTIMAL, cp_model.FEASIBLE), solver

    def plan(self, solver) -> dict[int, list[str]]:
        return {s: sorted(c for c in self.cands if solver.Value(self.x[c, s])) for s in self.sems}


def mus(model: _Model, active: list[str]) -> list[str]:
    """Deletion filter: drop each group in turn; keep it only if the rest become feasible without it."""
    core = list(active)
    for g in list(active):
        trial = [x for x in core if x != g]
        ok, _ = model.solve(trial)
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
    if not ok:
        conflict = mus(model, all_groups)
        user = [g for g in conflict if g.startswith("USER_")]
        if not user:
            raise RuntimeError(f"rules alone are infeasible: {conflict}")
        # closest valid plan: drop the student requests in the conflict, one at a time until feasible
        active = list(all_groups)
        for g in user:
            active.remove(g)
            dropped.append(g)
            ok, solver = model.solve(active)
            if ok:
                break
        if not ok:
            active = [g for g in all_groups if not g.startswith("USER_")]
            dropped = sorted(g for g in all_groups if g.startswith("USER_"))
            ok, solver = model.solve(active)
    for r in requests:  # name why a request was impossible on its own
        if r.course not in cands:
            conflict = sorted(set(conflict) | {f"{r.course}: {excluded.get(r.course, 'UNKNOWN_COURSE')}"})
    plan = model.plan(solver)
    covered = {k for cs in plan.values() for c in cs for k in kg.courses[c].teaches}
    self_paced = [t for t in unmet_targets(goal, states, profile) if t not in covered]
    return MacroResult("OK" if not conflict else "INFEASIBLE_RELAXED", plan, excluded, self_paced, conflict, dropped)
