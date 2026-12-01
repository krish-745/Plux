"""CP-SAT model. Every relaxable hard constraint belongs to a named group with its own enforcement
literal, so the same model serves planning (all groups on) and conflict search (a subset on).

Structural constraints (a course at most once, no two classes in the same slot, only offered
(course, term) pairs exist as variables) are always on: they are facts, not rules.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from ortools.sat.python import cp_model

from app.llm.schemas import RuleKind
from app.planner.problem import Problem
from app.planner.transcript_config import CONFIG

Pair = tuple[str, int]


@dataclass(frozen=True)
class Group:
    name: str
    kind: str  # rule | prereq | core | milestone | hours_cap | keep | headroom
    detail: str
    relaxable: bool
    data: dict[str, Any]
    add: Callable[[Built, cp_model.IntVar], None] = field(compare=False, repr=False)


@dataclass
class Built:
    p: Problem
    model: cp_model.CpModel
    x: dict[Pair, cp_model.IntVar]
    lits: dict[str, cp_model.IntVar] = field(default_factory=dict)

    def course_pairs(self, code: str) -> list[Pair]:
        return [k for k in self.x if k[0] == code]

    def term_pairs(self, term: int) -> list[Pair]:
        return [k for k in self.x if k[1] == term]

    def never(self, lit: cp_model.IntVar) -> None:
        """Under this group, the problem is impossible."""
        self.model.AddBoolOr([lit.Not()])


# --- group factories -----------------------------------------------------------------------------


def _per_term_linear(coef: Callable[[str], int], op: str, value: int) -> Callable[[Built, Any], None]:
    def add(b: Built, lit: Any) -> None:
        for t in b.p.terms:
            expr = sum(coef(c) * b.x[(c, t)] for c, _ in b.term_pairs(t))
            ct = b.model.Add(expr <= value) if op == "<=" else b.model.Add(expr >= value)
            ct.OnlyEnforceIf(lit)
    return add


def _forbid_pairs(pred: Callable[[Built, Pair], bool]) -> Callable[[Built, Any], None]:
    def add(b: Built, lit: Any) -> None:
        for pair in sorted(b.x):
            if pred(b, pair):
                b.model.Add(b.x[pair] == 0).OnlyEnforceIf(lit)
    return add


def _slot(b: Built, pair: Pair) -> Any:
    sid = b.p.pairs[pair]
    return b.p.slots[sid] if sid else None


def rule_group(p: Problem, r: Any) -> Group:
    s, v = r.spec, r.spec.value
    data = {"rule_id": r.id, "kind": s.kind.value, "params": s.params(), "scope": r.scope, "source": r.source}
    add: Callable[[Built, Any], None]
    if s.kind == RuleKind.max_credits_per_term:
        add = _per_term_linear(lambda c: p.courses[c].credits, "<=", v)
    elif s.kind == RuleKind.min_credits_per_term:
        add = _per_term_linear(lambda c: p.courses[c].credits, ">=", v)
    elif s.kind == RuleKind.max_courses_per_term:
        add = _per_term_linear(lambda c: 1, "<=", v)
    elif s.kind == RuleKind.max_weekly_hours:
        add = _per_term_linear(lambda c: p.courses[c].hours, "<=", v)
    elif s.kind == RuleKind.no_class_before:
        add = _forbid_pairs(lambda b, pr: (sl := _slot(b, pr)) is not None and sl.start < s.hour)
    elif s.kind == RuleKind.no_class_after:
        add = _forbid_pairs(lambda b, pr: (sl := _slot(b, pr)) is not None and sl.end > s.hour)
    elif s.kind == RuleKind.no_class_on_day:
        add = _forbid_pairs(lambda b, pr: (sl := _slot(b, pr)) is not None and s.day in sl.days)
    elif s.kind == RuleKind.avoid_course:
        add = _forbid_pairs(lambda b, pr: pr[0] == s.course_code)
    elif s.kind == RuleKind.require_course:
        def add(b: Built, lit: Any) -> None:
            if p.satisfied(s.course_code):
                return
            pairs = b.course_pairs(s.course_code)
            if not pairs:
                b.never(lit)
            else:
                b.model.Add(sum(b.x[k] for k in pairs) == 1).OnlyEnforceIf(lit)
    elif s.kind == RuleKind.max_online_credits:
        def add(b: Built, lit: Any) -> None:
            online = [k for k in sorted(b.x) if p.courses[k[0]].format == "online"]
            b.model.Add(sum(p.courses[k[0]].credits * b.x[k] for k in online) <= v).OnlyEnforceIf(lit)
    else:  # pragma: no cover - RuleKind is closed
        raise ValueError(s.kind)
    # Only the student's own rules can be relaxed by the student; institute rules need an exception.
    return Group(f"rule:{r.id}", "rule", r.description, r.scope == "student", data, add)


def prereq_groups(p: Problem) -> list[Group]:
    groups = []
    for code in p.candidates():
        for pre, kind in p.prereqs.get(code, []):
            if p.satisfied(pre):
                continue

            def add(b: Built, lit: Any, code: str = code, pre: str = pre, kind: str = kind) -> None:
                for _, t in b.course_pairs(code):
                    before = [k for k in b.course_pairs(pre) if (k[1] < t if kind == "prereq" else k[1] <= t)]
                    if not before:
                        b.model.Add(b.x[(code, t)] == 0).OnlyEnforceIf(lit)
                    else:
                        b.model.Add(sum(b.x[k] for k in before) >= b.x[(code, t)]).OnlyEnforceIf(lit)

            word = "before" if kind == "prereq" else "in or before the term of"
            why = "" if pre in p.role else f"; {pre} can't be planned: {p.pruned.get(pre, 'not a candidate')}"
            groups.append(Group(f"prereq:{code}<-{pre}", "prereq", f"{pre} must be passed {word} {code}{why}",
                                False, {"course": code, "prereq": pre, "kind": kind}, add))
    return groups


def core_groups(p: Problem) -> list[Group]:
    groups = []
    for code in p.core_required:
        def add(b: Built, lit: Any, code: str = code) -> None:
            pairs = b.course_pairs(code)
            if not pairs:
                b.never(lit)
            else:
                b.model.Add(sum(b.x[k] for k in pairs) == 1).OnlyEnforceIf(lit)

        why = f" ({p.pruned[code]})" if code in p.pruned else ""
        groups.append(Group(f"core:{code}", "core", f"Core course {code} must be taken in terms {p.start}-{p.end}{why}",
                            False, {"course": code}, add))
    return groups


def milestone_groups(p: Problem) -> list[Group]:
    groups = []
    for m in p.milestones:
        deadline = p.start + m.within_terms - 1
        if m.skill_id in p.mastered or not milestone_reachable(p, m.skill_id, deadline):
            continue

        def add(b: Built, lit: Any, skill: str = m.skill_id, deadline: int = deadline) -> None:
            pairs = [k for k in sorted(b.x) if k[1] <= deadline and skill in p.courses[k[0]].skills]
            if not pairs:
                b.never(lit)
            else:
                b.model.AddBoolOr([b.x[k] for k in pairs]).OnlyEnforceIf(lit)

        groups.append(Group(f"milestone:{m.id}", "milestone",
                            f"Milestone '{m.name}': {m.skill_id} covered by term {deadline}", True,
                            {"milestone": m.id, "skill": m.skill_id, "deadline": deadline, "goal": m.goal_id}, add))
    return groups


def milestone_reachable(p: Problem, skill: str, deadline: int) -> bool:
    """Some eligible offering could meet it. If none can, the milestone is reported, not enforced."""
    return any(t <= deadline and skill in p.courses[c].skills for c, t in p.pairs)


def hours_cap_group(p: Problem) -> Group:
    return Group("hours_cap", "hours_cap", f"At most {p.hours_cap} study hours a week (student profile)", True,
                 {"value": p.hours_cap}, _per_term_linear(lambda c: p.courses[c].hours, "<=", p.hours_cap))


def keep_groups(p: Problem) -> list[Group]:
    groups = []
    for k in p.keep:
        def add(b: Built, lit: Any, pair: Pair = (k.course_code, k.term)) -> None:
            if pair in b.x:
                b.model.Add(b.x[pair] == 1).OnlyEnforceIf(lit)
            else:
                b.never(lit)

        groups.append(Group(f"keep:{k.term}:{k.course_code}", "keep", f"Keep {k.course_code} in term {k.term}",
                            True, {"course": k.course_code, "term": k.term}, add))
    return groups


def headroom_groups(p: Problem) -> list[Group]:
    """Near the CGPA floor: no overload and fewer electives (T043). Absent above floor + margin, so students
    who are not near it get the same plan as before. A student may ask for an exception, hence relaxable."""
    if not p.near_floor:
        return []
    why = f"CGPA {p.cgpa} is within {CONFIG.near_floor_margin} of the floor {p.floor}"
    elective = {c for c, info in p.courses.items() if not info.is_core}
    cap, n = CONFIG.normal_load_credits, CONFIG.max_electives_near_floor

    def no_overload(b: Built, lit: Any) -> None:
        for t in b.p.terms:
            b.model.Add(sum(p.courses[c].credits * b.x[(c, t)] for c, _ in b.term_pairs(t)) <= cap).OnlyEnforceIf(lit)

    def few_electives(b: Built, lit: Any) -> None:
        for t in b.p.terms:
            b.model.Add(sum(b.x[(c, t)] for c, _ in b.term_pairs(t) if c in elective) <= n).OnlyEnforceIf(lit)

    return [
        Group("headroom:no_overload", "headroom", f"At most {cap} credits a term ({why})", True,
              {"value": cap, "cgpa": p.cgpa, "floor": p.floor}, no_overload),
        Group("headroom:electives", "headroom", f"At most {n} elective a term ({why})", True,
              {"value": n, "cgpa": p.cgpa, "floor": p.floor}, few_electives),
    ]


def budget_groups(p: Problem) -> list[Group]:
    """The credits lever: a ceiling on credits and on elective slots over the whole window."""
    groups = []
    if p.credit_budget is not None:
        n = p.credit_budget

        def credits_cap(b: Built, lit: Any) -> None:
            b.model.Add(sum(p.courses[c].credits * v for (c, _), v in sorted(b.x.items())) <= n).OnlyEnforceIf(lit)

        groups.append(Group("budget:credits", "budget", f"At most {n} credits in the window", True,
                            {"value": n}, credits_cap))
    if p.elective_budget is not None:
        m = p.elective_budget

        def elective_cap(b: Built, lit: Any) -> None:
            b.model.Add(sum(v for (c, _), v in sorted(b.x.items()) if not p.courses[c].is_core) <= m
                        ).OnlyEnforceIf(lit)

        groups.append(Group("budget:electives", "budget", f"At most {m} elective slots in the window", True,
                            {"value": m}, elective_cap))
    return groups


def all_groups(p: Problem) -> list[Group]:
    return [*(rule_group(p, r) for r in p.rules), hours_cap_group(p), *core_groups(p), *prereq_groups(p),
            *milestone_groups(p), *keep_groups(p), *headroom_groups(p), *budget_groups(p)]


# --- build ---------------------------------------------------------------------------------------


def build(p: Problem, groups: list[Group], *, objective: bool = True) -> Built:
    model = cp_model.CpModel()
    x = {pair: model.NewBoolVar(f"x[{pair[0]},{pair[1]}]") for pair in sorted(p.pairs)}
    b = Built(p, model, x)
    for code in p.candidates():
        pairs = b.course_pairs(code)
        if len(pairs) > 1:
            model.AddAtMostOne(x[k] for k in pairs)
    for t in p.terms:
        timed = [k for k in b.term_pairs(t) if p.pairs[k]]
        for i, a in enumerate(timed):
            for c in timed[i + 1:]:
                if p.slots[p.pairs[a]].overlaps(p.slots[p.pairs[c]]):
                    model.AddBoolOr([x[a].Not(), x[c].Not()])
    for g in groups:
        lit = model.NewBoolVar(f"g[{g.name}]")
        b.lits[g.name] = lit
        g.add(b, lit)
    model.AddAssumptions([b.lits[g.name] for g in groups])
    if objective:
        _objective(b)
    return b


def _objective(b: Built) -> None:
    p, w, x, model = b.p, b.p.request.weights, b.x, b.model
    terms = []
    for skill in sorted(p.gap_weights):
        teach = [k for k in sorted(x) if skill in p.courses[k[0]].skills]
        if not teach:
            continue
        cov = model.NewBoolVar(f"cov[{skill}]")
        model.Add(cov <= sum(x[k] for k in teach))
        terms.append(w.coverage * p.gap_weights[skill] * cov)
    for k in sorted(x):
        c = p.courses[k[0]]
        score = 0
        if c.format in p.preferred_formats:
            score += w.format
        score -= w.risk * p.risk_factor * c.difficulty
        score -= w.time * (k[1] - p.start)
        if p.role[k[0]] == "filler":
            score -= w.filler
        if score:
            terms.append(score * x[k])
    model.Maximize(sum(terms))
