"""The semester plan from the core loop's degree rules (V2_FINAL_INTEGRATION.md, step 8).

`solve_macro` has the signature of `experiments.prototype_1_3.macro.solve_macro`. It converts the host's profile,
goal, graph, states and requests to the `degree_rules` types, solves there, and converts the result back to the host's
`macro.MacroResult`. What `degree_rules` has no field for is applied around the call (see AROUND_THE_CALL).
`P1_SEMESTER_PLANNER=p1_3` selects the old planner; a failure of this one falls back to it with a warning.
"""

from __future__ import annotations

import ast
import logging
import os
import threading
from dataclasses import fields

from experiments.core_loop_final.degree_rules import graph as dr_graph
from experiments.core_loop_final.degree_rules import macro as dr_macro
from experiments.core_loop_final.degree_rules import schemas as dr_schemas
from experiments.prototype_1_3 import macro as p13_macro
from experiments.prototype_1_3.academic_rules import Registration

log = logging.getLogger("funda.semester")

MARK = "core_loop"
# Host behaviour that degree_rules has no field for, applied here around the call:
AROUND_THE_CALL = (
    "unknown-CGPA exclusions (CGPA_UNKNOWN reason, read by macro.cgpa_ask)",
    "academic_rules Registration refusals (missing release rows, minor/open-elective permission): course excluded",
    "placement requests (the orchestrator builds them; converted to degree_rules Requests)",
    "max_remaining_credits (REMAINING_CREDITS group) and remaining_open_electives (OPEN_ELECTIVE_SLOTS group, open IDE "
    "slots over the limit left empty with OPEN_ELECTIVE_SLOTS_USED), added to degree_rules' model by _CeilingModel",
    "RulesInfeasible / PlanningTimeout exceptions the routes catch (degree_rules raises RuntimeError)",
)
NOT_CARRIED = (
    "release prerequisite rows and first-year blanket prerequisites (Registration.prerequisites)",
    "release mutex rows (the catalogue's mutex pairs are carried)",
    "registered_courses lock for the current semester (degree_rules has rules['locked_current_courses'] instead)",
    "Course.mode == online credit cap (degree_rules uses is_nptel and the sem-7 internship rule)",
    "MacroResult.rule_refs",
)


def planner_name() -> str:
    return "p1_3" if os.environ.get("P1_SEMESTER_PLANNER", "").strip().lower() == "p1_3" else MARK


# ---- host -> degree_rules ----

_DR_PROFILE = set(dr_schemas.StudentProfile.model_fields)
_DR_STATE = set(dr_schemas.SkillKTState.model_fields)
_DR_COURSE = {f.name for f in fields(dr_graph.Course)}
_DR_GOAL = {f.name for f in fields(dr_graph.Goal)}
_UNKNOWN_GRADE = 0.9  # a completed course with no grade on file: passed, and not the DD that opens an improvement
_BASE: dict[int, tuple[object, dr_graph.KnowledgeGraph]] = {}


def _dc(obj, names, cls):
    return cls(**{n: getattr(obj, n) for n in names if hasattr(obj, n)})


def to_profile(p, locked: set[str] = frozenset()) -> dr_schemas.StudentProfile:
    data = {k: v for k, v in p.model_dump().items() if k in _DR_PROFILE}
    data["completed_courses"] = {c: (_UNKNOWN_GRADE if g is None else g) for c, g in p.completed_courses.items()}
    data["locked_out_nodes"] = set(p.locked_out_nodes) | set(locked)
    return dr_schemas.StudentProfile(**data)


def _base_graph(kg) -> dr_graph.KnowledgeGraph:
    seed = kg.seed
    held = _BASE.get(id(seed))
    if held is None or held[0] is not seed or len(held[1].micro) != len(kg.micro):
        clean = {**seed, "courses": [{k: v for k, v in c.items() if k in _DR_COURSE} for c in seed["courses"]]}
        if len(_BASE) > 4:
            _BASE.clear()
        held = _BASE[id(seed)] = (seed, dr_graph.KnowledgeGraph(clean))
    return held[1]


def to_graph(kg) -> dr_graph.KnowledgeGraph:
    """The degree_rules graph for this host graph or programme view: same micro graph, this view's own courses."""
    import copy

    base = _base_graph(kg)
    g = copy.copy(base)
    g.courses = {c: _dc(course, _DR_COURSE, dr_graph.Course) for c, course in kg.courses.items()}
    g.goals = {i: _dc(goal, _DR_GOAL, dr_graph.Goal) for i, goal in kg.goals.items()}
    g.programme = kg.programme
    g.mutex = list(kg.mutex)
    g.substitutes = {a: list(b) for a, b in kg.substitutes.items()}
    return g


def to_states(states) -> dict:
    return {k: dr_schemas.SkillKTState(**{n: v for n, v in s.model_dump().items() if n in _DR_STATE})
            for k, s in states.items()}


def _host_refusals(profile, kg, rules, required: set[str]) -> dict[str, str]:
    """Exclusions the host applies and degree_rules cannot: unknown CGPA and the academic_rules release."""
    release = rules.get("academic_rules")
    reg = Registration(kg, profile, release)
    out = {}
    for code, course in kg.courses.items():
        if code in profile.completed_courses or code in required:
            continue
        reason = p13_macro.cgpa_exclusion(profile, course) if not profile.cgpa_known else None
        reason = reason or reg.refusal(course)
        if reason:
            out[code] = reason
    return out


# ---- the two ceilings degree_rules has no field for ----

_CEILING_LOCK = threading.Lock()


def _ceiling_model(profile, kg, reg: Registration, built: list):
    """degree_rules' model plus the host's REMAINING_CREDITS and OPEN_ELECTIVE_SLOTS groups, as the old solver has them."""
    base = dr_macro._Model
    credits_cap = profile.max_remaining_credits
    limit = p13_macro.transcript_rules.open_elective_limit(profile)
    registered = set(profile.registered_courses)

    class _CeilingModel(base):
        def __init__(self, prof, goal, dkg, states, cands, requests, rules, req=None, recovery=None, summer=None):
            from dataclasses import replace

            req = req or dr_macro.requirements(prof, dkg, recovery)
            ahead = sorted((s for s in req.slots if p13_macro.open_slot(s)),
                           key=lambda s: (dkg.courses[req.slots[s][0]].semester or 0, s))
            self.over_open = ahead[limit:]
            own = req.courses
            if self.over_open:  # no open elective slot left for it: not required, its options count against the cap
                req = replace(req, slots={k: v for k, v in req.slots.items() if k not in self.over_open})
            super().__init__(prof, goal, dkg, states, cands, requests, rules, req, recovery, summer)
            built.append(self)
            m, x, sems = self.m, self.x, self.sems

            def group(name):
                lit = self.groups.get(name)
                if lit is None:
                    lit = self.groups[name] = m.NewBoolVar(name)
                return lit

            if credits_cap is not None:
                total = sum(round(dkg.courses[c].credits * 10) * x[c, s] for c in cands for s in sems)
                m.Add(total <= int(credits_cap * 10 + 1e-9)).OnlyEnforceIf(group("REMAINING_CREDITS"))
            electives = [c for c in cands if c in kg.courses and reg.open_elective(kg.courses[c]) and c not in registered
                         and (c not in own or p13_macro.open_slot(dkg.courses[c].elective_slot or ""))]
            m.Add(sum(x[c, s] for c in electives for s in sems) <= limit).OnlyEnforceIf(group("OPEN_ELECTIVE_SLOTS"))

    return _CeilingModel


# ---- degree_rules -> host ----

def to_result(res) -> p13_macro.MacroResult:
    return p13_macro.MacroResult(res.status, {int(s): list(c) for s, c in res.semesters.items()}, dict(res.excluded),
                                 list(res.self_paced), list(res.mus), list(res.dropped_requests), dict(res.programme))


def _translate(error: RuntimeError, rules: dict):
    text = str(error)
    if text.startswith("rules alone are infeasible"):
        try:
            core = list(ast.literal_eval(text.split(": ", 1)[1]))
        except (ValueError, SyntaxError, IndexError):
            core = [text]
        release = rules.get("academic_rules")
        return p13_macro.RulesInfeasible(core, release.explanations(core) if release else None)
    if "search limit" in text:
        return p13_macro.PlanningTimeout(text)
    return error


def solve_macro(profile, goal, kg, states, requests=None, rules=None) -> p13_macro.MacroResult:
    rules = {**p13_macro.DEFAULT_RULES, **(rules or {})}
    dr_kg = to_graph(kg)
    req = p13_macro.requirements(profile, kg)
    required = set(req.courses) | set(req.cores) | set(req.backlog_cores) | set(profile.registered_courses)
    refused = _host_refusals(profile, kg, rules, required)
    dr_profile = to_profile(profile, locked=set(refused))
    dr_rules = {k: v for k, v in rules.items() if k != "academic_rules"}
    if profile.registered_courses and "locked_current_courses" not in dr_rules:
        dr_rules["locked_current_courses"] = set(profile.registered_courses)
    dr_goal = dr_kg.goals.get(goal.id) or _dc(goal, _DR_GOAL, dr_graph.Goal)
    dr_requests = [dr_macro.Request(r.course, r.semester) for r in (requests or ())]
    built: list = []
    try:
        with _CEILING_LOCK:  # the model class is swapped for this call only
            original = dr_macro._Model
            dr_macro._Model = _ceiling_model(profile, kg, Registration(kg, profile, rules.get("academic_rules")), built)
            try:
                res = dr_macro.solve_macro(dr_profile, dr_goal, dr_kg, to_states(states), requests=dr_requests,
                                           rules=dr_rules)
            finally:
                dr_macro._Model = original
    except RuntimeError as error:
        raise _translate(error, rules) from error
    out = to_result(res)
    if built and built[-1].over_open:  # an open slot over the student's open elective slots left stays empty, with why
        left = p13_macro.transcript_rules.open_elective_limit(profile)
        why = f"{p13_macro.OPEN_SLOTS_USED}: {left} open elective slot{'s' if left != 1 else ''} left"
        out.programme.setdefault("not_placed", {}).update({slot: why for slot in built[-1].over_open})
    for code, why in refused.items():  # the host's reason, not the generic LOCKED_OUT one
        if code in out.excluded:
            out.excluded[code] = why
    return out


def verify_plan(plan: dict, profile, kg, states, rules: dict) -> list[str]:
    """The core loop's degree-rules verifier on a host plan: the same conversions as solve_macro."""
    from experiments.core_loop_final.degree_rules.verify import verify_plan as dr_verify

    dr_rules = {**dr_macro.DEFAULT_RULES, **{k: v for k, v in (rules or {}).items() if k != "academic_rules"}}
    v = dr_verify(plan, to_profile(profile), to_graph(kg), to_states(states), dr_rules)
    placed = {c: int(s) for s, cs in plan.get("semesters", {}).items() for c in cs}
    if profile.max_remaining_credits is not None:
        left = sum(kg.courses[c].credits for c in placed if c in kg.courses)
        if left > profile.max_remaining_credits + 1e-9:
            v.append(f"{left:g} credits planned, over the remaining-credits ceiling of {profile.max_remaining_credits:g}")
    reg = Registration(kg, profile, (rules or {}).get("academic_rules"))
    own = p13_macro.requirements(profile, kg).courses
    electives = sum(1 for c in placed if c in kg.courses and reg.open_elective(kg.courses[c])
                    and c not in profile.registered_courses
                    and (c not in own or p13_macro.open_slot(kg.courses[c].elective_slot or "")))
    slots = p13_macro.transcript_rules.open_elective_limit(profile)
    if electives > slots:
        v.append(f"{electives} open electives, only {slots} slots")
    return v
