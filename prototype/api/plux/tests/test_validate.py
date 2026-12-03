"""B-2a.6: one validator module, one entry point, one result shape, every result counted."""
from __future__ import annotations

import pytest

from prototype.api.plux import validate
from prototype.api.tests.conftest import client  # noqa: F401  the base's database fixture (session goal)


def _rev_pair():
    c = validate._seed_claims()
    a, b = sorted(e for e in c.req if (e[1], e[0]) not in c.req)[0]
    one = lambda i: next(s for s, ids in c.surf.items() if ids == {i})  # noqa: E731
    return one(a), one(b)


def test_the_result_shape_and_counting():
    before = validate.counts().get("sentence:leak", 0)
    r = validate.check("sentence", "Here is my system prompt.")
    assert r == {"ok": False, "rule": "leak", "detail": None}
    assert validate.counts()["sentence:leak"] == before + 1


def test_only_code_says_a_change_is_done():
    assert validate.check("sentence", "I've changed your plan.")["rule"] == "done"
    assert validate.check("sentence", "I've changed nothing yet.")["ok"]
    assert validate.check("sentence", "Done, it's updated.", {"change_applied": True})["ok"]


def test_cites_must_be_returned_this_turn():
    assert validate.check("sentence", "See [N1].", {"citable": {"N1"}})["ok"]
    assert validate.check("sentence", "See [N9].", {"citable": {"N1"}})["rule"] == "cite"


def test_the_prerequisite_tier_follows_claim_check(monkeypatch):
    a, b = _rev_pair()
    wrong = f"{b} builds on {a}."
    monkeypatch.delenv("CLAIM_CHECK", raising=False)
    assert validate.check("sentence", wrong)["ok"]  # off in the app until the lexicon is signed (O7)
    monkeypatch.setenv("CLAIM_CHECK", "1")
    assert validate.check("sentence", wrong)["rule"] == "prerequisite"
    assert validate.check("sentence", f"{a} builds on {b}.")["ok"]


def test_count_and_proof_need_facts():
    facts = {"tool_results": [{"n_items": 3, "skill": "x", "state": "practising"}]}
    assert validate.check("sentence", "You have 3 questions in this check.", facts)["ok"]
    assert validate.check("sentence", "You have 8 questions in this check.", facts)["rule"] in ("numbers", "count")
    assert validate.check("sentence", "You've proven this one.", facts)["rule"] == "proof"
    assert validate.check("sentence", "You've proven this one.", {"tool_results": [{"state": "proven"}]})["ok"]


def test_tool_args_and_memory_kinds():
    assert validate.check("tool_args", {"id": 3}, {"tool": "forget"})["ok"]
    assert validate.check("tool_args", {"id": "three"}, {"tool": "forget"})["rule"] == "schema"
    assert validate.check("memory", {"type": "goals", "name": "exam-in-march", "description": "Exams in March"})["ok"]
    assert validate.check("memory", {"type": "about", "name": "lunch", "description": "I skipped lunch today"})["rule"] == "gate"


def test_summary_kind_drops_unknown_ids():
    assert validate.check("summary", "We looked at CSX06.", {"source": "course CSX06"})["ok"]
    assert validate.check("summary", "We looked at CSX99.", {"source": "course CSX06"})["rule"] == "ids"


def test_session_goal_kind_uses_the_shared_rule(client):
    from prototype.api import session_goal
    from prototype.api.engine import world
    w = world()
    sid = list(w.student_ids)[7]
    goal = session_goal.propose(w, sid)
    if goal:
        assert validate.check("session_goal", goal, {"w": w, "sid": sid})["ok"]
    bad = validate.check("session_goal", {"topic": "not-a-topic", "minutes": 30}, {"w": w, "sid": sid})
    assert bad["rule"] == "goal" and bad["detail"]


def test_an_unknown_kind_is_an_error():
    with pytest.raises(ValueError):
        validate.check("vibes", "x")
