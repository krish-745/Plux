"""Part 4: the pure rules. Capabilities (part 8 §8.2.3), the ask-or-undo rule (§4.7.1), and the door's tool round."""

from __future__ import annotations

import json

import pytest

from prototype.api import control
from prototype.api.modeldoor.capabilities import _lookup, capabilities


def test_capabilities_find_openrouter_ids_under_the_local_map(monkeypatch):
    monkeypatch.delenv("LLM_SUPPORTS_TOOLS", raising=False)
    monkeypatch.delenv("LLM_CONTEXT_WINDOW", raising=False)
    c = capabilities("openrouter/openai/gpt-5.4-mini")
    assert c["tools"] and c["window"] == 272000


def test_capability_overrides_win(monkeypatch):
    _lookup.cache_clear()
    monkeypatch.setenv("LLM_SUPPORTS_TOOLS", "0")
    monkeypatch.setenv("LLM_CONTEXT_WINDOW", "32000")
    c = capabilities("openrouter/openai/gpt-5.4-mini")
    assert not c["tools"] and c["window"] == 32000 and set(c["overridden"]) == {"LLM_SUPPORTS_TOOLS",
                                                                                 "LLM_CONTEXT_WINDOW"}


DELTA = {"added_courses": [], "removed_courses": ["CSX06"], "moved_courses": [], "inserted_micro_bundles": [],
         "pruned_micro_bundles": [], "mus_conflicts": [], "options_withdrawn": [], "coverage": None,
         "standing": None, "other_changes": []}


CLEAN = {**DELTA, "removed_courses": []}


@pytest.mark.parametrize("field,value,rule", [
    ("moved_courses", [{"course": "MA204", "from": 5, "to": 6}], "extra_courses"),
    ("added_courses", ["HSX03"], "extra_courses"),
    ("options_withdrawn", ["micro_recursion"], "options_gone"),
    ("coverage", {"level": "partial"}, "coverage"),
    ("standing", {"band": "warning"}, "standing"),
    ("inserted_micro_bundles", [{}, {}, {}, {}], "week_churn"),
    ("mus_conflicts", ["CS201 in 5"], "conflicts"),
    ("other_changes", ["programme"], "unknown"),
])
def test_each_surprise_rule_fires_on_its_own_field(field, value, rule):
    d = {**DELTA, field: value}
    found = control.surprises("reject_course", {"code": "CSX06"}, d)
    assert [f["rule"] for f in found] == [rule]


def test_the_named_course_is_never_its_own_surprise_and_no_delta_means_unknown():
    assert control.surprises("reject_course", {"code": "CSX06"}, DELTA) == []
    assert [f["rule"] for f in control.surprises("reject_course", {"code": "CSX06"}, None)] == ["unknown"]


@pytest.mark.parametrize("kind,origin,text,payload,delta,expected", [
    ("evidence", "evidence", "", {}, None, "log_only"),  # case 1
    ("admin", "admin", "", {}, None, "log_only"),  # case 2
    ("reject_course", "student_ui", "", {"code": "CSX06"}, None, "apply_undo"),  # case 3, inverse exists
    ("change_goal", "student_request", "switch me to AI", {"goal_id": "GOAL_AI"}, DELTA, "ask"),  # case 4
    ("set_hours", "professor", "", {"hours_per_week": 6}, DELTA, "ask"),  # case 5
    ("set_hours", "student_request", "cut my hours to 6", {"hours_per_week": 6}, CLEAN, "ask"),  # case 6 off by default
    ("set_hours", "student_request", "cut my hours to six", {"hours_per_week": 6}, CLEAN, "ask"),
    ("set_hours", "student_request", "fewer hours please", {"hours_per_week": 6}, CLEAN, "ask"),  # case 7: inexact
    ("reject_course", "student_request", "drop CSX06", {"code": "CSX06"},
     {**DELTA, "moved_courses": [{"course": "MA204"}]}, "ask"),  # case 7: a surprise
    ("revert", "revert", "", {}, CLEAN, "apply_undo"),  # case 8
])
def test_the_eight_cases(kind, origin, text, payload, delta, expected):
    ctl, _ = control.decide(kind, origin, text, payload, {"valid": True, "delta": delta})
    assert ctl == expected


def test_chat_changes_ask_by_default_and_case_6_is_opt_in(monkeypatch):
    """A plan change asked for in chat always waits for Accept or Reject (TIER-2), unless the switch turns case 6 on."""
    monkeypatch.delenv("CONTROL_CHAT_APPLY_UNDO", raising=False)
    args = ("set_hours", "student_request", "cut my hours to 6", {"hours_per_week": 6}, {"valid": True, "delta": CLEAN})
    assert control.decide(*args)[0] == "ask"
    monkeypatch.setenv("CONTROL_CHAT_APPLY_UNDO", "1")
    assert control.decide(*args)[0] == "apply_undo"
    assert control.decide("set_hours", "student_request", "cut my hours to six", {"hours_per_week": 6},
                          {"valid": True, "delta": CLEAN})[0] == "apply_undo"


def test_surprise_words_name_only_what_fired():
    found = control.surprises("reject_course", {"code": "CSX06"}, {**DELTA, "moved_courses": [{"course": "MA204"}]})
    assert control.surprise_words("reject_course", {"code": "CSX06"}, found) == "It also changes MA204."


class _Msg:
    def __init__(self, content, tool_calls=None):
        self.content, self.tool_calls = content, tool_calls or []


class _Resp:
    def __init__(self, msg):
        self.choices = [type("C", (), {"message": msg, "finish_reason": "tool_calls"})()]
        self.usage = {"prompt_tokens": 10, "completion_tokens": 2}


def test_the_door_sends_tools_one_at_a_time_and_parses_calls(tmp_path, monkeypatch):
    from prototype.api.config import get_door_settings
    from prototype.api.modeldoor.door import ModelDoor
    from prototype.api.modeldoor.store import Store

    monkeypatch.setenv("LLM_MODEL", "openrouter/openai/gpt-5.4-mini")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_CACHE", "0")
    monkeypatch.delenv("LLM_FAKE", raising=False)  # under LLM_FAKE=1 the door answers itself and never calls `fake`
    seen = {}

    def fake(**kw):
        seen.update(kw)
        calls = [{"id": "c1", "type": "function", "function": {"name": "look_up", "arguments": '{"what": "readiness"}'}},
                 {"id": "c2", "type": "function", "function": {"name": "recall", "arguments": "not json"}}]
        return _Resp(_Msg("", calls))

    ds = get_door_settings()
    door = ModelDoor(ds, Store(tmp_path), completion_fn=fake)
    r, calls = door.complete_tools(call_type="turn", messages=[{"role": "user", "content": "hi"}],
                                   tools=[{"type": "function", "function": {"name": "look_up", "parameters": {}}}])
    assert r.ok and seen["tool_choice"] == "auto" and seen["parallel_tool_calls"] is False and seen["tools"]
    assert seen["model"].startswith("openrouter/") and "extra_body" in seen
    assert calls[0]["name"] == "look_up" and calls[0]["arguments"] == {"what": "readiness"}
    assert calls[1]["arguments"] == {"_unparsed": "not json"}
    assert json.dumps(seen["messages"])  # serialisable as sent
