"""The Personalise pipeline (PS 2.3), end to end.

    free text --LLM edge--> GoalSpec + RuleSpecs (enum-checked; else a clarifying question)
              --deterministic--> prune -> CP-SAT plan | minimal conflict + verified repairs
              --independent validator--> refuse anything that fails
              --store--> versioned plan
              --LLM edge--> narrative checked against the plan's facts (else a template)

The LLM never decides feasibility. With no model configured every step still runs, using the
keyword parser and the template.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.domain import PlanRequest
from app.graph.store import GraphStore
from app.llm.client import LLMClient, count_llm_calls
from app.llm.explain import Explanation, explain_infeasibility, explain_plan
from app.llm.parse import parse_goal, parse_rules
from app.llm.schemas import Clarification, GoalSpec, RuleSpec
from app.service import StoredPlan, create_plan

CODE_TOKEN = re.compile(r"\b[A-Z]{2,4}\d{3}\b")


class ClosedWorldBreach(Exception):
    """An output named a course code that isn't in the catalogue. Never returned."""


class PersonaliseResult(BaseModel):
    status: str  # plan | infeasible | clarify
    student_id: str
    goal: GoalSpec | None = None
    rules: list[RuleSpec] = Field(default_factory=list)
    parser: str | None = None  # llm | keyword | guard
    clarification: Clarification | None = None
    plan: StoredPlan | None = None
    explanation: Explanation | None = None
    llm_calls: list[str] = Field(default_factory=list)


def personalise(session: Session, graph: GraphStore, student_id: str, text: str,
                llm: LLMClient | None, *, explain: bool = True) -> PersonaliseResult:
    with count_llm_calls() as calls:
        result = _run(session, graph, student_id, text, llm, explain)
    result.llm_calls = list(calls)
    assert_closed_world(result, graph)
    return result


def _run(session: Session, graph: GraphStore, student_id: str, text: str, llm: LLMClient | None,
         explain: bool) -> PersonaliseResult:
    base = {"student_id": student_id}
    goal = parse_goal(text, graph, llm)
    if goal.clarification or goal.goal is None:
        return PersonaliseResult(status="clarify", clarification=goal.clarification, parser=goal.parser, **base)
    rules = parse_rules(text, graph, llm)
    if rules.clarification and not rules.rules:
        return PersonaliseResult(status="clarify", goal=goal.goal, clarification=rules.clarification,
                                 parser=rules.parser, **base)

    spec = goal.goal
    req = PlanRequest(
        student_id=student_id,
        goal_ids=spec.goal_ids,
        horizon_terms=spec.horizon_terms,
        rules=rules.rules,
        preferred_formats=spec.preferred_formats or None,  # empty: fall back to the student's profile
        focus_skill_ids=spec.focus_skill_ids,
    )
    stored = create_plan(session, graph, req)  # raises PlanRejected if the validator disagrees
    words = None
    if explain:
        if stored.plan is not None:
            words = explain_plan(stored.plan, graph, llm, frozen=stored.frozen_items, diff=stored.diff)
        else:
            words = explain_infeasibility(stored.infeasibility, graph, llm)
    return PersonaliseResult(
        status="plan" if stored.plan is not None else "infeasible", goal=spec, rules=rules.rules,
        parser=goal.parser, clarification=rules.clarification, plan=stored, explanation=words, **base,
    )


def assert_closed_world(result: BaseModel, graph: GraphStore) -> None:
    unknown = set(CODE_TOKEN.findall(result.model_dump_json())) - set(graph.course_codes())
    if unknown:
        raise ClosedWorldBreach(f"output names codes outside the catalogue: {sorted(unknown)}")
