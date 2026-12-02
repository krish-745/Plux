from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from app.domain import Infeasibility, PlanContent, PlanRequest
from app.graph.store import GraphStore
from app.llm.client import FakeLLM, count_llm_calls
from app.llm.explain import check_text, explain_infeasibility, explain_plan, plan_facts
from app.llm.schemas import RuleKind, RuleSpec
from app.planner.conflicts import plan_or_explain

NO_8AM = RuleSpec(kind=RuleKind.no_class_before, hour=9)


@pytest.fixture
def plan(session: Session, graph: GraphStore) -> PlanContent:
    out = plan_or_explain(session, graph, PlanRequest(student_id="stu-a", goal_ids=["G-SDE"], rules=[NO_8AM]))
    assert isinstance(out, PlanContent)
    return out


def test_checker(plan: PlanContent, graph: GraphStore) -> None:
    facts = plan_facts(plan, graph)
    code = plan.items[0].course_code
    assert check_text(f"Start with {code} in term {plan.start_term}.", facts).ok
    bad = check_text("Take CS999 and you'll be done in 17 weeks.", facts)
    assert not bad.ok and bad.unknown_codes == ["CS999"] and bad.unknown_numbers == ["17"]
    assert check_text("Also take zz-123.", facts).unknown_codes == ["ZZ123"]  # case and hyphen normalised
    assert check_text("CS304 is out of reach for now.", facts).ok  # named in a not-covered reason


def test_llm_text_accepted(plan: PlanContent, graph: GraphStore) -> None:
    code = plan.items[0].course_code
    llm = FakeLLM(text_reply=[f"You start with {code}. It builds the base for what follows."])
    with count_llm_calls() as calls:
        out = explain_plan(plan, graph, llm)
    assert out.source == "llm" and code in out.text and calls == ["complete_text"]


def test_hallucination_retried_then_template(plan: PlanContent, graph: GraphStore) -> None:
    llm = FakeLLM(text_reply=["Take ZZ101 first.", "Take ZZ101 and 3 more courses in 99 days."])
    out = explain_plan(plan, graph, llm)
    assert out.source == "template" and out.rejected_attempts == 2
    assert "ZZ101" not in out.text and check_text(out.text, plan_facts(plan, graph)).ok


def test_retry_succeeds(plan: PlanContent, graph: GraphStore) -> None:
    code = plan.items[-1].course_code
    llm = FakeLLM(text_reply=["Take ZZ101.", f"Finish with {code}."])
    out = explain_plan(plan, graph, llm)
    assert out.source == "llm" and out.rejected_attempts == 1 and len(llm.calls) == 2


def test_no_llm_uses_template(plan: PlanContent, graph: GraphStore) -> None:
    with count_llm_calls() as calls:
        out = explain_plan(plan, graph, None)
    assert out.source == "template" and calls == []
    for i in plan.items:
        assert i.course_code in out.text


def test_templates_always_pass_checker(session: Session, graph: GraphStore) -> None:
    reqs = [
        PlanRequest(student_id="stu-a", goal_ids=["G-SDE", "G-PM"]),
        PlanRequest(student_id="stu-b", goal_ids=["G-MLE"]),
        PlanRequest(student_id="stu-a", goal_ids=["G-SDE"], rules=[RuleSpec(kind=RuleKind.max_courses_per_term,
                                                                            value=1)]),
    ]
    for req in reqs:
        out = plan_or_explain(session, graph, req)
        if isinstance(out, PlanContent):
            e = explain_plan(out, graph, None)
            assert check_text(e.text, plan_facts(out, graph)).ok, e.text
        else:
            assert isinstance(out, Infeasibility)
            e = explain_infeasibility(out, graph, None)
            assert "6 credits" in e.text


def test_infeasibility_llm_checked(session: Session, graph: GraphStore) -> None:
    out = plan_or_explain(session, graph, PlanRequest(
        student_id="stu-a", goal_ids=["G-SDE"], rules=[RuleSpec(kind=RuleKind.max_courses_per_term, value=1)]))
    assert isinstance(out, Infeasibility)
    llm = FakeLLM(text_reply=["Drop to 0 courses and take MA999.", "Your 1-course limit clashes with the "
                                                                    "6-credit minimum."])
    e = explain_infeasibility(out, graph, llm)
    assert e.source == "llm" and e.rejected_attempts == 1
