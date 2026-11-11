from __future__ import annotations

import json
import os

import pytest

from app.graph.store import GraphStore
from app.llm.client import FakeLLM, count_llm_calls, get_llm
from app.llm.parse import Catalogue, goal_schema, parse_goal, parse_rules
from app.llm.schemas import RuleKind, RuleSpec


def goal_json(**kw: object) -> str:
    base = {"goal_ids": ["G-SDE"], "horizon_terms": 4, "focus_skill_ids": [], "preferred_formats": [], "clarify": None}
    return json.dumps(base | kw)


def test_parse_goal_valid(graph: GraphStore) -> None:
    llm = FakeLLM(json_reply=[goal_json(preferred_formats=["project"])])
    with count_llm_calls() as calls:
        out = parse_goal("I want to become an SDE in 2 years", graph, llm)
    assert out.goal and out.goal.goal_ids == ["G-SDE"] and out.goal.horizon_terms == 4
    assert out.goal.preferred_formats == ["project"]
    assert calls == ["complete_json"]


def test_parse_goal_rejects_unknown_id_then_retries(graph: GraphStore) -> None:
    llm = FakeLLM(json_reply=[goal_json(goal_ids=["G-ASTRONAUT"]), goal_json()])
    out = parse_goal("sde please", graph, llm)
    assert out.goal and out.goal.goal_ids == ["G-SDE"]
    assert len(llm.calls) == 2


def test_parse_goal_two_bad_answers_gives_clarification(graph: GraphStore) -> None:
    llm = FakeLLM(json_reply=["not json", goal_json(goal_ids=["G-NOPE"])])
    out = parse_goal("something", graph, llm)
    assert out.goal is None and out.clarification is not None
    assert "invalid twice" in out.clarification.reason


def test_parse_goal_empty_goal_asks(graph: GraphStore) -> None:
    llm = FakeLLM(json_reply=[goal_json(goal_ids=[], clarify="Do you mean software or ML?")])
    out = parse_goal("I want a good job", graph, llm)
    assert out.clarification and out.clarification.question == "Do you mean software or ML?"


def test_unknown_course_code_never_reaches_llm(graph: GraphStore) -> None:
    llm = FakeLLM()  # would raise if called
    out = parse_goal("SDE, and I must take CS999", graph, llm)
    assert out.clarification and "catalogue" in out.clarification.question
    assert "CS999" not in out.model_dump_json()  # never echoed
    assert llm.calls == []


def test_schema_enums_come_from_graph(graph: GraphStore) -> None:
    schema = goal_schema(Catalogue.from_graph(graph))
    assert schema["properties"]["goal_ids"]["items"]["enum"] == graph.goal_ids()


def test_parse_rules_strict(graph: GraphStore) -> None:
    good = {"kind": "no_class_before", "value": None, "hour": 9, "day": None, "course_code": None}
    llm = FakeLLM(json_reply=[json.dumps({"rules": [good], "clarify": None})])
    out = parse_rules("no 8am classes", graph, llm)
    assert out.rules == [RuleSpec(kind=RuleKind.no_class_before, hour=9)]


def test_parse_rules_rejects_mismatched_params(graph: GraphStore) -> None:
    bad = {"kind": "max_courses_per_term", "value": None, "hour": 3, "day": None, "course_code": None}
    ok = {"kind": "max_courses_per_term", "value": 3, "hour": None, "day": None, "course_code": None}
    llm = FakeLLM(json_reply=[json.dumps({"rules": [bad], "clarify": None}),
                              json.dumps({"rules": [ok], "clarify": None})])
    out = parse_rules("max 3 courses a term", graph, llm)
    assert out.rules == [RuleSpec(kind=RuleKind.max_courses_per_term, value=3)]


def test_parse_rules_rejects_code_outside_catalogue(graph: GraphStore) -> None:
    bad = {"kind": "avoid_course", "value": None, "hour": None, "day": None, "course_code": "XX100"}
    llm = FakeLLM(json_reply=[json.dumps({"rules": [bad], "clarify": None})] * 2)
    out = parse_rules("avoid the hard one", graph, llm)
    assert out.rules == [] and out.clarification is not None


def test_keyword_fallback(graph: GraphStore) -> None:
    g = parse_goal("I want to become an SDE in 2 years, no 8am classes", graph, None)
    assert g.goal and g.goal.goal_ids == ["G-SDE"] and g.goal.horizon_terms == 4 and g.parser == "keyword"
    r = parse_rules("I want to become an SDE in 2 years, no 8am classes, max 3 courses", graph, None)
    assert set(r.rules) == {RuleSpec(kind=RuleKind.no_class_before, hour=9),
                            RuleSpec(kind=RuleKind.max_courses_per_term, value=3)}
    assert parse_goal("I like turtles", graph, None).clarification is not None


@pytest.mark.live
@pytest.mark.skipif(not (os.environ.get("LLM_MODEL") and os.environ.get("RUN_LIVE_LLM")),
                    reason="set LLM_MODEL, LLM_API_KEY and RUN_LIVE_LLM=1")
def test_live_parse_goal(graph: GraphStore) -> None:
    out = parse_goal("I want to become a software engineer in 2 years", graph, get_llm())
    assert out.goal and "G-SDE" in out.goal.goal_ids
