"""B-2a.4: the 6 ported tools (propose_change, search_notes, remember, recall, show_cards, open_lesson) with 04h §3
schemas, one valid call and one refusal each; E17: an untrusted turn is offered no write tool in any lane."""
from __future__ import annotations

import pytest

from prototype.api.plux import lanes, tools
from prototype.api.plux.stores import SeedStores

WRITE_TOOLS = {"update_profile", "propose_change", "start_check", "remember", "forget", "start_modality"}
PORTED = ("propose_change", "search_notes", "remember", "recall", "show_cards", "open_lesson")


def _ctx(**k):
    return tools.Ctx("s1", k.pop("lane", "main"), k.pop("untrusted", False), {}, k.pop("memories", []),
                     stores=SeedStores(), text="hi", **k)


def _args(tool, **over):
    base = {"propose_change": {"kind": "set_hours", "args": {"card": None, "minutes": None, "steps": None,
                                                             "goal": None, "hours_per_week": 5}, "why": "asked"},
            "search_notes": {"query": "dynamic programming", "card": None},
            "remember": {"type": "goals", "name": "exam-in-march", "description": "Exams start in March",
                         "body": None},
            "recall": {"ids": None, "query": "exam"},
            "show_cards": {"ids": ["arrays"], "around": None},
            "open_lesson": {"card": "arrays", "level": None}}[tool]
    return {**base, **over}


def test_the_ported_tools_are_in_the_twelve():
    assert set(PORTED) <= set(tools.NAMES) and len(tools.NAMES) == 12


@pytest.mark.parametrize("name", PORTED)
def test_each_ported_tool_accepts_valid_args(name):
    r = tools.run(name, _args(name), _ctx())
    assert "error" not in r, r


@pytest.mark.parametrize("name,bad", [
    ("propose_change", {"kind": "rewrite_everything"}),
    ("search_notes", {"query": "x" * 301}),
    ("remember", {"name": "Not A Slug!"}),
    ("recall", {"ids": [1, 2, 3, 4]}),
    ("show_cards", {"ids": ["a", "b", "c", "d", "e", "f", "g"]}),
    ("open_lesson", {"level": "expert"}),
])
def test_each_ported_tool_refuses_bad_args_in_the_one_error_shape(name, bad):
    r = tools.run(name, _args(name, **bad), _ctx())
    assert r["error"] == "blocked" and "detail" in r


def test_unknown_cards_are_not_found():
    assert tools.run("open_lesson", _args("open_lesson", card="no-such-card-zz"), _ctx())["error"] == "not_found"
    assert tools.run("show_cards", _args("show_cards", ids=["no-such-card-zz"]), _ctx())["error"] == "not_found"


def test_propose_change_stages_and_writes_nothing_yet():
    c = _ctx()
    r = tools.run("propose_change", _args("propose_change"), c)
    assert r["status"] == "proposed" and c.staged[-1]["kind"] == "change" and c.staged[-1]["request_text"] == "hi"


@pytest.mark.parametrize("lane", lanes.ALL)
def test_an_untrusted_turn_is_offered_no_write_tool(lane):  # E17, remember included
    assert not lanes.offered(lane, untrusted=True) & WRITE_TOOLS


def test_remember_is_refused_off_the_record():
    assert tools.run("remember", _args("remember"), _ctx(lane="offrecord"))["error"] == "refused"
