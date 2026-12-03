"""B-2a.9: a blocked change names the rule and the best valid option, with no number that isn't in the result; Adobe
case 8 (an infeasible move) through Plux on the Postgres test database."""
from __future__ import annotations

import json
import re

import pytest

from prototype.api.plux import explain
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import DbLedger
from prototype.api.plux.stores import BaseStores
from prototype.api.tests.conftest import client  # noqa: F401  the base's database fixture, reused (no copy)

NUM = re.compile(r"\d+(?:\.\d+)?")


@pytest.mark.parametrize("rule,words", [
    ("rules alone are infeasible: ['CREDIT_CAP_S5']", "the credit limit for semester 5"),
    ("TOTAL_CREDIT_CAP_S6", "the total credit limit for semester 6"),
    ("PREREQ_CSX06", "the prerequisites of CSX06"),
    ("the planner plans 1 to 40 hours a week; 55 is outside that", "the planner plans 1 to 40 hours a week"),
])
def test_the_rule_in_plain_words(rule, words):
    assert words in explain.rule_sentence(rule)


@pytest.mark.parametrize("result", [
    {"error": "blocked", "detail": {"rule_text": "the planner plans 1 to 40 hours a week; 55 is outside that",
                                    "nearest": 40}},
    {"error": "blocked", "detail": {"blocked_by": "rules alone are infeasible: ['CREDIT_CAP_S5', 'PREREQ_CSX21']",
                                    "nearest": None}},
    {"error": "blocked", "detail": {"blocked_by": "CSX06 is compulsory", "nearest": ["CSX11"]}},
    {"blocked": {"hours_per_week": {"rule_text": "a week has only 168 hours, so 200 can't be right",
                                    "nearest": None}}},
])
def test_no_number_that_is_not_in_the_result(result):
    said = " ".join(explain.sentences([result]))
    assert said and set(NUM.findall(said)) <= set(NUM.findall(json.dumps(result)))


def test_the_best_valid_option_is_named_or_its_absence_said():
    assert explain.nearest_sentence(40.0, " hours a week") == "The nearest that works is 40 hours a week."
    assert explain.nearest_sentence(None) == explain.NO_NEAREST


class _Script:
    def __init__(self, *steps):
        self.steps = list(steps)

    def next(self, offered, messages=None):
        return self.steps.pop(0)


def test_case_8_an_infeasible_goal_change_names_the_rule(client, monkeypatch):
    from prototype.api import proposals
    st = BaseStores()
    sid = list(st.w.student_ids)[131 % len(st.w.student_ids)]
    other = next(g for g in st.w.kg.goals if g != st.w.profile(sid).goal_id)
    monkeypatch.setitem(st.w.buddy.rules, "max_total_credits_per_sem", 1)  # as the base's case 8 test does
    st.w.__dict__.pop("_previews", None)
    for c in proposals.open_for(st.w, sid):
        proposals.decline(st.w, sid, c["id"])
    out = run_turn(TurnIn(sid, f"switch my goal to {other}"), ledger=DbLedger(st), sleep=lambda s: None, stores=st,
                   model=_Script({"tool": "propose_change", "args": {"kind": "change_goal", "args": {
                       "card": None, "minutes": None, "steps": None, "goal": other, "hours_per_week": None},
                       "why": "asked"}}, {"text": "Let's look at that."}))
    said = " ".join(out.sentences)
    assert "credit limit" in said and ("nearest that works" in said or explain.NO_NEAREST in said)
    assert proposals.open_for(st.w, sid) == []  # nothing was proposed or changed


def test_impossible_hours_name_the_limit_and_40(client):
    st = BaseStores()
    sid = list(st.w.student_ids)[132 % len(st.w.student_ids)]
    out = run_turn(TurnIn(sid, "I can study 55 hours a week"), ledger=DbLedger(st), sleep=lambda s: None, stores=st,
                   model=_Script({"tool": "update_profile", "args": {"goal": None, "programme": None,
                                                                     "semesters_done": None, "hours_per_week": 55}},
                                 {"text": "Sure."}))
    assert out.sentences[:2] == ["I can't make that change: the planner plans 1 to 40 hours a week; 55 is outside that.",
                                 "The nearest that works is 40 hours a week."]
