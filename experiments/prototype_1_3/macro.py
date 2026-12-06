"""Module 9: the multi-semester course solver (CP-SAT), with minimal conflicts for impossible requests.

Every hard rule is a named group guarded by an assumption literal. When a student's request makes
the model infeasible, a deletion filter over those groups finds a minimal unsatisfiable subset
(MUS), and the closest valid plan drops only the student requests in it.
Deterministic: one worker, fixed seed, fixed time limit in deterministic units.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import floor

from ortools.sat.python import cp_model

from experiments.prototype_1_3 import ordinance, transcript_rules
from experiments.prototype_1_3.academic_rules import MISSING_SOURCE, Registration
from experiments.prototype_1_3.graph import Course, Goal, KnowledgeGraph, fixed_load
from experiments.prototype_1_3.rules import DEFAULT_RULES
from experiments.prototype_1_3.schemas import CgpaAsk, CgpaGate, SkillKTState, StudentProfile

SCALE = 100
# A programme's open (interdisciplinary) elective slots: IDE-I, IDE-II ... An IDE course is open to B.Tech/BS students
# outside the offering department (rule R059) and the release lists each one as an open elective of its IDE group.
OPEN_SLOT_PREFIX = "IDE-"
OPEN_SLOTS_USED = "OPEN_ELECTIVE_SLOTS_USED"  # why an open slot over the student's open elective slots left stays empty


def open_slot(slot: str) -> bool:
    return slot.startswith(OPEN_SLOT_PREFIX)


def open_slots_kept(req: "Requirements", kg, profile) -> tuple[list[str], list[str]]:
    """The programme's open elective slots still ahead, split into those the student's open elective slots left can
    fill (earliest semester first) and those that are over it. `remaining_open_electives` counts what is left to take."""
    ahead = sorted((s for s in req.slots if open_slot(s)),
                   key=lambda s: (kg.courses[req.slots[s][0]].semester or 0, s))
    keep = transcript_rules.open_elective_limit(profile)
    return ahead[:keep], ahead[keep:]


class RulesInfeasible(RuntimeError):
    def __init__(self, rules: list[str], references: list[str] | None = None) -> None:
        super().__init__(f"rules alone are infeasible: {rules}")
        self.rules = rules
        self.references = references or []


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
    rule_refs: list[str] = field(default_factory=list)


@dataclass
class Requirements:
    """What a student's own programme requires from the semesters still ahead. Empty for a student of another
    programme (the catalogue holds one programme's semesters and slots) and for the mock seed."""

    cores: list[str] = field(default_factory=list)  # compulsory, not completed, programme semester still ahead
    slots: dict[str, list[str]] = field(default_factory=dict)  # slot still ahead and not yet used -> its options
    backlog_cores: list[str] = field(default_factory=list)  # compulsory, semester already passed, not completed
    missed_slots: list[str] = field(default_factory=list)  # slot whose semester passed with no course taken
    sizes: dict[str, int] = field(default_factory=dict)  # a slot needing more than one course -> how many are left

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
        elif c.semester < cur and c.code not in profile.courses_not_on_record:
            r.backlog_cores.append(c.code)  # a course the record cannot show is not a failed one
    sizes = getattr(kg, "slot_sizes", {})
    for slot, opts in sorted(kg.slots().items()):
        size = sizes.get(slot, 1)
        if size > 1:  # a group over several semesters (R049): what is still to take, in the semesters still ahead
            left = size - sum(1 for o in opts if o in done)
            terms = [kg.courses[o].semester for o in opts if kg.courses[o].semester is not None]
            if left <= 0 or not terms:
                continue
            if any(cur <= t <= last for t in terms):
                r.slots[slot] = opts
                r.sizes[slot] = left
            elif max(terms) < cur:
                r.missed_slots.append(slot)
            continue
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


def open_slots_ahead(profile: StudentProfile, kg: KnowledgeGraph) -> int | None:
    """How many of the programme's open (IDE-) slots are still ahead of a student, or None when the catalogue holds
    no curriculum for their programme (then there is nothing to count). `requirements` is read at call time, so the
    app's per-programme view (programmes.install) applies."""
    req = requirements(profile, kg)
    if not (req.cores or req.slots or req.backlog_cores or req.missed_slots):
        return None
    return sum(1 for s in req.slots if open_slot(s))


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


def cgpa_ask(profile: StudentProfile, kg: KnowledgeGraph, excluded: dict[str, str],
             registration: Registration | None = None) -> CgpaAsk | None:
    """Ask once for the missing profile field when a considered course runs within the plan horizon."""
    if profile.cgpa_known:
        return None
    terms = semesters(profile)
    courses: list[CgpaGate] = []
    for code, reason in sorted(excluded.items()):
        if not reason.startswith("CGPA_UNKNOWN ("):
            continue
        course = kg.courses.get(code)
        if course and any(allowed_in(course, term, profile.current_semester) for term in terms):
            minor = registration.minor_minimum(course) if registration and " per " in reason else None
            minimum = minor[0] if minor else course.min_cgpa
            courses.append({"course": code, "min_cgpa": minimum})
    return cgpa_question(courses) if courses else None


def unmet_targets(goal: Goal, states: dict[str, SkillKTState], profile: StudentProfile) -> list[str]:
    return sorted(
        t for t in goal.targets if not states[t].proficiency_demonstrated and t not in profile.locked_out_nodes
    )


def goal_skills(goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], profile: StudentProfile
                ) -> dict[str, float]:
    """The course topics a goal still asks for, with their weights. Its own targets (unmet), and for each external
    target (kg.ext_goal_targets: what the goal needs beyond the syllabus) the course topic it is the copy of
    (x_<topic> is the external copy of <topic>) and the course topics it requires first. A topic the student has
    shown or rejected does not count."""
    out = {t: goal.weights.get(t, 1.0) for t in unmet_targets(goal, states, profile)}
    for ext, w in getattr(kg, "ext_goal_targets", {}).get(goal.id, {}).items():
        same = ext[2:] if ext.startswith("x_") else ext
        linked = [same] if same in kg.micro else []
        linked += [p for p in (getattr(kg, "ext_skills", {}).get(ext) or {}).get("requires", []) if p in kg.micro]
        for t in linked:
            state = states.get(t)
            if t not in out and t not in profile.locked_out_nodes and not (state and state.proficiency_demonstrated):
                out[t] = w
    return out


def candidates(
    profile: StudentProfile, goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], requests: list[Request],
    registration: Registration | None = None,
) -> tuple[list[str], dict[str, str]]:
    registration = registration or Registration(kg, profile, None)
    kg = registration.kg
    req = requirements(profile, registration.home)
    unmet = set(unmet_targets(goal, states, profile))
    # courses that serve the goal or were asked for, and everything they need first: a prerequisite
    # that teaches nothing the goal wants still has to be plannable, or the course behind it is lost
    considered: set[str] = set()
    todo = [r.course for r in requests] + list(goal.courses)
    todo += [code for code, c in kg.courses.items() if unmet & set(c.teaches)]
    todo += sorted(req.courses)  # the programme's own, whatever the goal
    todo += list(profile.registered_courses)  # this semester's registration is fixed, so always plannable
    while todo:
        c = todo.pop()
        if c in considered or c not in kg.courses:
            continue
        considered.add(c)
        todo += registration.prerequisites(kg.courses[c])
    cands, excluded = [], {}
    compulsory = set(req.cores) | set(req.backlog_cores)  # a rejection never removes one of these
    for code in sorted(considered):
        c = kg.courses[code]
        if code in profile.completed_courses:
            continue
        if code in profile.locked_out_nodes and code not in compulsory:
            excluded[code] = "REJECTED_BY_STUDENT"
        elif (reason := registration.refusal(c) or cgpa_exclusion(profile, c)) is not None:
            excluded[code] = reason
        else:
            cands.append(code)
    # a course whose prerequisite is neither done nor plannable can't be planned either
    changed = True
    while changed:
        changed = False
        for code in list(cands):
            for p, source in registration.prerequisites(kg.courses[code]).items():
                if p not in profile.completed_courses and p not in cands:
                    cands.remove(code)
                    if source and (p not in kg.courses or excluded.get(p, "").startswith(MISSING_SOURCE)):
                        excluded[code] = f"{MISSING_SOURCE}: {source.reference} requires {p}. Verified eligibility is not published."
                    elif source:
                        excluded[code] = f"PREREQ_NOT_PLANNABLE ({p}) per {source.reference}"
                    else:
                        excluded[code] = f"PREREQ_NOT_PLANNABLE ({p})" if p in kg.courses else "PREREQ_UNKNOWN"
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


def blocked(code: str, profile: StudentProfile, kg: KnowledgeGraph, seen=None,
            registration: Registration | None = None) -> str | None:
    """Why a course cannot be planned in time, or None: a prerequisite that is neither completed nor able to run in an
    earlier semester (recursively). Checked before solving, so an impossible requirement is reported, not searched."""
    seen = set() if seen is None else seen
    if code in seen:
        return None
    seen.add(code)
    c = kg.courses[code]
    mine = _earliest(c, profile.current_semester)
    prereqs = registration.prerequisites(c) if registration else dict.fromkeys(c.prereqs)
    for p, source in prereqs.items():
        ref = f" per {source.reference}" if source else ""
        if p in profile.completed_courses:
            continue
        if p not in kg.courses:
            return f"needs {p}, which is not in the catalogue{ref}"
        e = _earliest(kg.courses[p], profile.current_semester)
        if mine is not None and e is not None and e >= mine:
            return f"needs {p} first, and {p} cannot run before semester {mine}{ref}"
        why = blocked(p, profile, kg, seen, registration)
        if why:
            return f"needs {p} first, which {why}{ref}"
    return None


class _Model:
    def __init__(self, profile, goal, registration, states, cands, requests, rules):
        kg = registration.kg
        self.m = cp_model.CpModel()
        self.sems = semesters(profile)
        self.cands = cands
        self.x = {(c, s): self.m.NewBoolVar(f"x_{c}_{s}") for c in cands for s in self.sems}
        self.groups: dict[str, cp_model.IntVar] = {}
        m, x, sems = self.m, self.x, self.sems
        self.req = req = requirements(profile, registration.home)
        own = req.courses  # the programme's courses: not extras, so the extra-credit and open-elective caps skip them

        def group(name):
            lit = self.groups.get(name)
            if lit is None:
                lit = self.groups[name] = m.NewBoolVar(name)
            return lit

        self.blocked: dict[str, str] = {}
        for c in req.cores:  # every compulsory course still ahead, in its own semester
            why = blocked(c, profile, kg, registration=registration)
            if why:
                self.blocked[c] = why
            elif c in cands:
                m.Add(sum(x[c, s] for s in sems) == 1).OnlyEnforceIf(group(f"PROGRAMME_CORE_{c}"))
        _, self.over_open = open_slots_kept(req, registration.home, profile)
        for slot, opts in req.slots.items():  # exactly one course in every elective slot still ahead
            if slot in self.over_open:  # no open elective slot left for it: its options count against the cap below
                continue
            live = [c for c in opts if c in cands and not blocked(c, profile, kg, registration=registration)]
            if not live and opts:
                self.blocked[slot] = blocked(opts[0], profile, kg, registration=registration) or "no option can be planned"
            if live:  # one course, or for a larger group (R049) as many as it still needs
                m.Add(sum(x[c, s] for c in live for s in sems) == req.sizes.get(slot, 1)).OnlyEnforceIf(
                    group(f"PROGRAMME_SLOT_{slot}"))
        self.tracks: dict[str, dict[str, list[str]]] = {}
        self.track_y: dict[str, dict[str, cp_model.IntVar]] = {}
        for slot, tracks in getattr(registration.home, "slot_tracks", {}).items():
            # One track per group (R049): a course can be planned only in the chosen track, and a course already
            # completed fixes the track. The objective picks the track whose courses serve the goal most.
            opts = [c for cs in tracks.values() for c in cs]
            done_here = [c for c in opts if c in profile.completed_courses]
            if not any(c in cands for c in opts) and not done_here:
                continue
            self.tracks[slot] = tracks
            g = group(f"ONE_TRACK_{slot}")
            y = {t: m.NewBoolVar(f"track_{slot}_{t}") for t in tracks}
            m.Add(sum(y.values()) <= 1).OnlyEnforceIf(g)
            for c in dict.fromkeys(opts):
                inside = [y[t] for t, cs in tracks.items() if c in cs]
                if c in cands:
                    for s in sems:
                        m.Add(x[c, s] <= sum(inside)).OnlyEnforceIf(g)
                elif c in done_here:
                    m.Add(sum(inside) >= 1).OnlyEnforceIf(g)
            need = req.sizes.get(slot, getattr(registration.home, "slot_sizes", {}).get(slot, 1))
            for t, cs in tracks.items():  # a chosen track carries the group's courses (so its bonus below is earned)
                m.Add(sum(x[c, s] for c in cs if c in cands for s in sems) >= need * y[t])
            self.track_y[slot] = y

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
            if start := registration.minor_start(course):
                earliest, source = start
                for s in sems:
                    if s < earliest and not (s == profile.current_semester and c in reg):
                        m.Add(x[c, s] == 0).OnlyEnforceIf(group(source.rule_id))
            for p, source in registration.prerequisites(course).items():
                if p in profile.completed_courses:
                    continue
                g = group(source.rule_id if source else f"PREREQ_{p}_BEFORE_{c}")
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
        credit_source, hour_source = registration.total_cap, registration.contact_cap
        tot_cap = (ordinance.to_graph_credits(credit_source.row["value"]) if credit_source
                   else rules.get("max_total_credits_per_sem"))
        hrs_cap = hour_source.row["value"] if hour_source else rules.get("max_contact_hours_per_sem")
        count_home = not registration.release or registration.home.follows_programme(profile.programme)
        for s in sems:
            fx_cr, fx_hr = fixed_load(registration.home, profile.completed_courses, s, cands) if count_home else (0, 0)
            # a core course the programme puts here stays fixed load here while the plan leaves it out
            home = [c for c in cands if count_home and c in registration.home.courses and kg.courses[c].course_type == "Core"
                    and kg.courses[c].semester == s]
            left = {c: 1 - sum(x[c, t] for t in sems) for c in home}
            if tot_cap is not None:  # ordinance 8.4(b), fixed load counted
                tenths = sum(round(kg.courses[c].credits * 10) * x[c, s] for c in cands)
                tenths += sum(round(kg.courses[c].credits * 10) * left[c] for c in home)
                g = group(credit_source.rule_id if credit_source else f"TOTAL_CREDIT_CAP_S{s}")
                limit = floor(tot_cap * 10 + 1e-9) if credit_source else round(tot_cap * 10)
                m.Add(tenths + round(fx_cr * 10) <= limit).OnlyEnforceIf(g)
            if hrs_cap is not None:
                # EAA contact hours are outside the weekly cap (the core loop's degree rules, ported)
                tenths = sum(0 if kg.courses[c].course_type == "EAA" else round(kg.courses[c].weekly_workload_hrs * 10) * x[c, s]
                             for c in cands)
                tenths += sum(0 if kg.courses[c].course_type == "EAA" else round(kg.courses[c].weekly_workload_hrs * 10) * left[c]
                              for c in home)
                g = group(hour_source.rule_id if hour_source else f"CONTACT_HOURS_CAP_S{s}")
                limit = floor(hrs_cap * 10 + 1e-9) if hour_source else round(hrs_cap * 10)
                m.Add(tenths + round(fx_hr * 10) <= limit).OnlyEnforceIf(g)
        if online := registration.online_cap:
            # Completed online credits consume the same programme allowance as future online registrations.
            planned_online = sum(round(kg.courses[c].credits * SCALE) * x[c, s]
                                 for c in cands if kg.courses[c].mode == "online" for s in sems)
            remaining = max(0, floor(ordinance.to_graph_credits(online.row["value"]) * SCALE + 1e-9)
                            - round(registration.online_completed() * SCALE))
            m.Add(planned_online <= remaining).OnlyEnforceIf(group(online.rule_id))
        if profile.max_remaining_credits is not None:  # a student or admin ceiling on all credits left to plan
            total = sum(round(kg.courses[c].credits * 10) * x[c, s] for c in cands for s in sems)
            m.Add(total <= floor(profile.max_remaining_credits * 10 + 1e-9)).OnlyEnforceIf(group("REMAINING_CREDITS"))
        # every open elective counts: an extra one, and one filling the programme's own open (IDE) slots
        # (a course registered this semester is already taken: it does not use a slot that is left)
        electives = [c for c in cands if registration.open_elective(kg.courses[c]) and c not in reg
                     and (c not in own or open_slot(registration.home.courses[c].elective_slot or ""))]
        m.Add(sum(x[c, s] for c in electives for s in sems) <= transcript_rules.open_elective_limit(profile)).OnlyEnforceIf(
            group("OPEN_ELECTIVE_SLOTS")
        )
        slots: dict[str, list[str]] = {}
        for c in cands:
            if kg.courses[c].elective_slot and not registration.foreign(kg.courses[c]):
                slots.setdefault(kg.courses[c].elective_slot, []).append(c)
        for slot, cs in sorted(slots.items()):  # one course per DE slot, counting one the student already completed
            used = sum(1 for k in profile.completed_courses if k in registration.home.courses
                       and not registration.foreign(kg.courses[k]) and kg.courses[k].elective_slot == slot)
            size = getattr(registration.home, "slot_sizes", {}).get(slot, 1)
            m.Add(sum(x[c, s] for c in cs for s in sems) <= max(0, size - used)).OnlyEnforceIf(
                group(f"ONE_PER_SLOT_{slot}"))
        for a, b, source in registration.mutexes():
            if a in cands and b in cands:
                g = group(source.rule_id if source else f"MUTEX_{a}_{b}")
                for s in sems:
                    m.Add(x[a, s] + x[b, s] <= 1).OnlyEnforceIf(g)
        for r in requests:
            g = group(r.group)
            if r.course in cands and r.semester in sems:
                m.Add(x[r.course, r.semester] == 1).OnlyEnforceIf(g)
            else:
                m.AddBoolOr([]).OnlyEnforceIf(g)  # impossible on its own: course or semester not plannable

        wanted = goal_skills(goal, kg, states, profile)  # the goal's targets and its external targets' course topics
        value = {}
        for c in cands:
            v = sum(wanted[k] * d for k, d in kg.courses[c].teaches.items() if k in wanted)
            v += 1.0 if c in goal.courses else 0.0
            value[c] = int(round(v * SCALE))
        self.value = value
        self.goal_name = goal.name
        n = len(sems)
        # most coverage first; then earlier semesters; ties broken by course code order
        objective = sum((value[c] * (n + 1) * 10 - (s - sems[0]) * 10 - i) * x[c, s]
                        for i, c in enumerate(cands) for s in sems)
        # The track that serves the goal best comes first: its bonus outweighs every course's value together, so extra
        # courses never push the student into another track. No goal signal in any track: no bonus, first complete one.
        bound = sum(abs(value[c]) * (n + 1) * 10 + len(cands) + n * 10 for c in cands) + 1
        self.best_track: dict[str, str] = {}
        for slot, y in self.track_y.items():
            score = {t: sum(value.get(c, 0) for c in cs if c in value) for t, cs in self.tracks[slot].items()}
            best = max(score, key=lambda t: score[t])
            if score[best] > 0:
                self.best_track[slot] = best
                objective += bound * y[best]
        m.Maximize(objective)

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
    release = rules.get("academic_rules")
    registration = Registration(kg, profile, release)
    kg = registration.kg
    cands, excluded = candidates(profile, goal, kg, states, requests, registration)
    model = _Model(profile, goal, registration, states, cands, requests, rules)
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
            raise RulesInfeasible(core, release.explanations(core) if release else None)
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
    refs = release.explanations(conflict) if release else []
    return MacroResult(status, plan, excluded, self_paced, conflict, [d for d in dropped if d.startswith("USER_")],
                       prog, refs)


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
        if len(pick) > 1:  # a group taking several courses: each pick and why
            fits = [c for c in pick if model.value.get(c, 0) > 0]
            slots[slot] = {"course": (fits or pick)[0], "courses": pick, "goal_fit": fits,
                           "pick": "goal fit" if fits else "no goal signal: first options"}
            mine = [c for c in opts if c in profile.completed_courses] + pick
            track = next((t for t, cs in model.tracks.get(slot, {}).items() if set(mine) <= set(cs)), None)
            if track:
                slots[slot]["track"] = track
                slots[slot]["pick"] = (f"goal fit: the {track} track serves {model.goal_name}" if fits
                                       else f"no goal signal: the first complete track, {track}")
        elif pick:
            fits = model.value.get(pick[0], 0) > 0
            slots[slot] = {"course": pick[0], "pick": "goal fit" if fits else "no goal signal: first option"}
        elif all(o in profile.locked_out_nodes for o in opts):
            not_placed[slot] = "ALL_OPTIONS_REJECTED"
        elif slot in model.over_open:
            left = transcript_rules.open_elective_limit(profile)
            not_placed[slot] = f"{OPEN_SLOTS_USED}: {left} open elective slot{'s' if left != 1 else ''} left"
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


# The semester planner the host app installs (prototype/api/core_loop_semester.py via programmes.install). None, or
# P1_SEMESTER_PLANNER=p1_3, means this module's own solver. A failure of the installed one falls back to it.
SEMESTER_SOLVER = None


def solve_semester(profile, goal, kg, states, requests=None, rules=None) -> MacroResult:
    import logging
    import os

    solver = SEMESTER_SOLVER
    # A remaining-credits ceiling (Admin case 8, a student's own limit) is not carried by the core loop's degree rules
    # (core_loop_semester.NOT_CARRIED), so a plan under one stays with this solver, which enforces and explains it.
    if solver is not None and getattr(profile, "max_remaining_credits", None) is None \
            and os.environ.get("P1_SEMESTER_PLANNER", "").strip().lower() != "p1_3":
        try:
            res = solver(profile, goal, kg, states, requests=requests, rules=rules)
            res.planner = "core_loop"
            return res
        except Exception as error:  # noqa: BLE001 - any failure of the new planner falls back to the old one
            logging.getLogger("funda.semester").warning(
                "core loop semester planner failed (%s: %s); using the prototype_1_3 planner", type(error).__name__, error)
    res = solve_macro(profile, goal, kg, states, requests=requests, rules=rules)
    res.planner = "p1_3"
    return res
