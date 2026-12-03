"""B-2a.5: the 6 new tools (update_profile, start_check, forget, ask_choice, start_modality, explain_path), one test
each plus its refusal, in process (SeedStores). The base versions are in test_tools_base.py."""
from __future__ import annotations

from prototype.api.plux import tools
from prototype.api.plux.stores import SeedStores


def _ctx(memories=None, page=None):
    return tools.Ctx("s1", "main", False, page or {}, memories or [], stores=SeedStores(), text="hi")


def test_update_profile_saves_what_was_said_and_names_what_is_missing():
    c = _ctx()
    r = tools.run("update_profile", {"goal": None, "programme": "cse", "semesters_done": 4, "hours_per_week": None}, c)
    assert r == {"saved": ["programme", "semesters_done"], "missing": ["goal"]}


def test_update_profile_refuses_an_impossible_value():
    r = tools.run("update_profile", {"goal": None, "programme": None, "semesters_done": 12, "hours_per_week": None},
                  _ctx())
    assert r["error"] == "blocked"


def test_start_check_on_a_known_card():
    c = _ctx()
    r = tools.run("start_check", {"kind": "prove_it", "card": "arrays"}, c)
    assert "error" not in r and c.staged[-1]["kind"] == "check"


def test_start_check_refuses_an_unknown_card():
    assert tools.run("start_check", {"kind": "review", "card": "no-such-card-zz"}, _ctx())["error"] == "not_found"


def test_forget_a_memory_that_exists():
    c = _ctx(memories=[{"id": 4, "type": "goals", "name": "x", "description": "y", "body": "", "status": "active"}])
    assert tools.run("forget", {"id": 4}, c) == {"forgotten": 4} and c.staged[-1]["status"] == "forgotten"


def test_forget_refuses_a_memory_that_does_not():
    assert tools.run("forget", {"id": 99}, _ctx())["error"] == "not_found"


def test_ask_choice_shows_one_question():
    c = _ctx()
    assert tools.run("ask_choice", {"question": "Which first?", "options": ["DP", "Graphs"]}, c) == {"asked": True}
    assert c.shows[-1]["kind"] == "choice"


def test_ask_choice_refuses_a_second_question_and_bad_options():
    c = _ctx()
    tools.run("ask_choice", {"question": "Which first?", "options": ["DP", "Graphs"]}, c)
    assert tools.run("ask_choice", {"question": "And then?", "options": ["A", "B"]}, c)["error"] == "blocked"
    assert tools.run("ask_choice", {"question": "Pick", "options": ["only one"]}, _ctx())["error"] == "blocked"


def test_start_modality_starts_a_mock():
    c = _ctx()
    assert tools.run("start_modality", {"kind": "M4", "card": None}, c)["session"]["kind"] == "M4"


def test_start_modality_refuses_an_unknown_mode():
    assert tools.run("start_modality", {"kind": "M99", "card": None}, _ctx())["error"] == "blocked"


def test_explain_path_forward_names_what_a_card_needs_and_opens():
    r = tools.run("explain_path", {"card": "arrays", "direction": "forward"}, _ctx())
    assert set(r) >= {"card", "needs", "leads_to"} and r["card"] == "arrays"


def test_explain_path_back_is_gated_until_g_edge():
    assert tools.run("explain_path", {"card": "arrays", "direction": "back"}, _ctx()) == {
        "error": "gated", "detail": {"gate": "G-EDGE"}}
