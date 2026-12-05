"""Validator tests: every valid plan passes; each kind of perturbation is caught."""

from __future__ import annotations

import ast
import random
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.config import ROOT
from app.domain import KeepItem, PlanContent, PlanItem, PlanRequest, TermSummary
from app.graph.store import GraphStore
from app.llm.schemas import RuleKind, RuleSpec
from app.models import Course, Offering, Rule
from app.planner.conflicts import plan_or_explain
from app.planner.problem import load_rules
from app.validator.check import load_facts, validate_plan

NO_8AM = RuleSpec(kind=RuleKind.no_class_before, hour=9)
BASE = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"], rules=[NO_8AM])


@pytest.fixture
def base(session: Session, graph: GraphStore) -> PlanContent:
    out = plan_or_explain(session, graph, BASE)
    assert isinstance(out, PlanContent)
    assert validate_plan(session, BASE, out) == []
    return out


def item(session: Session, code: str, term: int) -> PlanItem:
    c = session.get(Course, code)
    off = session.get(Offering, (code, term))
    return PlanItem(term=term, course_code=code, title=c.title if c else code, credits=c.credits if c else 3,
                    weekly_hours=c.weekly_hours if c else 3, format=c.format if c else "lecture",
                    timeslot=off.timeslot_id if off else None, covers=[], serves_goals=[], reason="goal")


def with_items(plan: PlanContent, items: list[PlanItem]) -> PlanContent:
    """Swap the items and rebuild term summaries, so only the intended defect remains."""
    items = sorted(items, key=lambda i: (i.term, i.course_code))
    terms = [TermSummary(term=t.term, name=t.name, credits=sum(i.credits for i in items if i.term == t.term),
                         weekly_hours=sum(i.weekly_hours for i in items if i.term == t.term),
                         courses=[i.course_code for i in items if i.term == t.term]) for t in plan.terms]
    return plan.model_copy(update={"items": items, "terms": terms})


def kinds(session: Session, plan: PlanContent, req: PlanRequest = BASE) -> set[str]:
    return {v.kind for v in validate_plan(session, req, plan)}


def term_of(plan: PlanContent, code: str) -> int:
    return next(i.term for i in plan.items if i.course_code == code)


def test_institute_online_limit_is_ignored_in_existing_databases(session: Session) -> None:
    session.add_all([
        Rule(id="R-ONLINE", kind="max_online_credits", scope="institute", params={"value": 4}),
        Rule(id="personal-online-cap", kind="max_online_credits", scope="student", student_id="stu-a",
             params={"value": 6}),
    ])
    session.flush()

    assert {r.id for r in load_rules(session, "stu-a", []) if r.spec.kind == RuleKind.max_online_credits} == {
        "personal-online-cap",
    }
    assert {rid for rid, kind, _, _ in load_facts(session, "stu-a").rules if kind == "max_online_credits"} == {
        "personal-online-cap",
    }


def test_unknown_course(session: Session, base: PlanContent) -> None:
    bad = with_items(base, [*base.items, item(session, "ZZ999", 3)])
    assert "unknown_course" in kinds(session, bad)


def test_not_offered(session: Session, base: PlanContent) -> None:
    moved = [i.model_copy(update={"term": 4}) if i.course_code == "CS201" else i for i in base.items]
    assert "not_offered" in kinds(session, with_items(base, moved))


def test_duplicate(session: Session, base: PlanContent) -> None:
    dup = base.items[0].model_copy(update={"term": base.items[0].term + 2})
    assert "duplicate" in kinds(session, with_items(base, [*base.items, dup]))


def test_already_passed(session: Session, base: PlanContent) -> None:
    assert "already_passed" in kinds(session, with_items(base, [*base.items, item(session, "CS102", 4)]))


def test_mastered_content(session: Session, base: PlanContent) -> None:
    assert "mastered_content" in kinds(session, with_items(base, [*base.items, item(session, "CS302", 4)]))


def test_prerequisite_order(session: Session, base: PlanContent) -> None:
    # CS305 needs CS203 (term 4); put it before.
    t = term_of(base, "CS203")
    early = item(session, "CS305", t - 2) if t - 2 >= 3 else None
    plan = with_items(base, [*base.items, early or item(session, "CS305", t)])
    assert "prerequisite" in kinds(session, plan, PlanRequest(student_id="stu-a", goal_ids=["G-SDE"]))


def test_eligibility_cgpa(session: Session) -> None:
    req = PlanRequest(student_id="stu-b", goal_ids=["G-MLE"])
    plan = plan_or_explain(session, GraphStore.from_session(session), req)
    assert isinstance(plan, PlanContent)
    assert "eligibility" in kinds(session, with_items(plan, [*plan.items, item(session, "CS303", 6)]), req)


def test_eligibility_year(session: Session, base: PlanContent) -> None:
    assert "eligibility" in kinds(session, with_items(base, [*base.items, item(session, "CS304", 3)]))


def test_slot_clash(session: Session, base: PlanContent) -> None:
    t = term_of(base, "CS201")  # TT-10; CS304 is TT-10 in the same odd terms
    plan = with_items(base, [*base.items, item(session, "CS304", t)])
    assert "slot_clash" in kinds(session, plan)


def test_rule_8am(session: Session, base: PlanContent) -> None:
    plan = with_items(base, [*base.items, item(session, "CS305", 6)])  # MWF-08
    assert any(k.startswith("rule:request:") for k in kinds(session, plan))


def test_rule_max_credits(session: Session, base: PlanContent) -> None:
    req = BASE.model_copy(update={"rules": [NO_8AM, RuleSpec(kind=RuleKind.max_credits_per_term, value=5)]})
    assert "rule:request:1" in kinds(session, base, req)


def test_institute_max_credits(session: Session, base: PlanContent) -> None:
    from app.models import Rule
    session.get(Rule, "R-MAXCR").params = {"value": 5}
    assert "rule:R-MAXCR" in kinds(session, base)


def test_rule_min_credits(session: Session, base: PlanContent) -> None:
    t = base.items[-1].term
    plan = with_items(base, [i for i in base.items if i.term != t])
    assert "rule:R-MINCR" in kinds(session, plan)


def test_avoid_rule(session: Session, base: PlanContent) -> None:
    code = next(i.course_code for i in base.items if i.reason in ("goal", "filler"))
    req = BASE.model_copy(update={"rules": [NO_8AM, RuleSpec(kind=RuleKind.avoid_course, course_code=code)]})
    assert any(k.startswith("rule:request:") for k in kinds(session, base, req))


def test_core_missing(session: Session, base: PlanContent) -> None:
    plan = with_items(base, [i for i in base.items if i.course_code != "MA201"])
    assert "core_missing" in kinds(session, plan)


def test_milestone(session: Session, base: PlanContent) -> None:
    graph_teachers = {"CS201", "CS306"}  # teach S-GRAPH
    plan = with_items(base, [i.model_copy(update={"term": 5}) if i.course_code in graph_teachers else i
                             for i in base.items if not (i.course_code in graph_teachers and i.term > 4)])
    assert "milestone" in kinds(session, plan)


def test_hours_cap(session: Session, base: PlanContent) -> None:
    req = BASE.model_copy(update={"rules": []})
    session.get(__import__("app.models", fromlist=["Student"]).Student, "stu-a").weekly_hours_cap = 5
    assert "hours_cap" in kinds(session, base, req)


def test_keep(session: Session, base: PlanContent) -> None:
    req = BASE.model_copy(update={"keep": [KeepItem(term=6, course_code="CS305")]})
    assert "keep" in kinds(session, base, req)


def test_tampered_details(session: Session, base: PlanContent) -> None:
    items = [base.items[0].model_copy(update={"credits": 1}), *base.items[1:]]
    assert "data_mismatch" in kinds(session, with_items(base, items))


def test_term_summary_tamper(session: Session, base: PlanContent) -> None:
    terms = [base.terms[0].model_copy(update={"credits": 99}), *base.terms[1:]]
    assert "data_mismatch" in kinds(session, base.model_copy(update={"terms": terms}))


def test_every_returned_plan_validates(session: Session, graph: GraphStore) -> None:
    """Property: across random requests, whatever the planner returns passes the validator."""
    rng = random.Random(0)
    codes = graph.course_codes()
    pool = [
        lambda: RuleSpec(kind=RuleKind.no_class_before, hour=rng.choice([9, 10])),
        lambda: RuleSpec(kind=RuleKind.max_courses_per_term, value=rng.randint(2, 4)),
        lambda: RuleSpec(kind=RuleKind.max_weekly_hours, value=rng.randint(10, 20)),
        lambda: RuleSpec(kind=RuleKind.no_class_on_day, day=rng.choice(["Mon", "Tue"])),
        lambda: RuleSpec(kind=RuleKind.avoid_course, course_code=rng.choice(codes)),
        lambda: RuleSpec(kind=RuleKind.require_course, course_code=rng.choice(codes)),
    ]
    plans = 0
    for _ in range(40):
        req = PlanRequest(
            student_id=rng.choice(["stu-a", "stu-b"]),
            goal_ids=rng.sample(["G-SDE", "G-MLE", "G-PM"], rng.randint(1, 2)),
            horizon_terms=rng.randint(1, 4),
            rules=[rng.choice(pool)() for _ in range(rng.randint(0, 2))],
        )
        out = plan_or_explain(session, graph, req)
        if isinstance(out, PlanContent):
            plans += 1
            assert validate_plan(session, req, out) == [], req
    assert plans >= 10


def test_validator_does_not_import_planner() -> None:
    for path in (ROOT / "app" / "validator").glob("*.py"):
        tree = ast.parse(Path(path).read_text())
        for node in ast.walk(tree):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            for m in mods:
                assert not m.startswith(("app.planner", "app.graph", "ortools")), f"{path.name} imports {m}"
