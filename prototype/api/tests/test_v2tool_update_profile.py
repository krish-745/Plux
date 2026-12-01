"""LLM v2 tool 1, update_profile(goal, programme, semesters_done, hours_per_week) (04c §3; 04h §3).

Decided 2026-12-01: draft only. It fills the onboarding draft of a student with no goal yet, through onboarding's own
step check and save, staged until the turn commits. Pairs the draft needs (programme with semester) wait in `missing`
until both are known. A student with a profile gets `unsupported`: goal and hours changes go through propose_change,
so the student approves them and can undo."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api.v2tools import update_profile as U

GOALS = {"goal_software_engineer", "goal_data_scientist"}


class FakeDraft:
    def __init__(self, facts=None, finished=False):
        self.facts = facts or {}
        self.finished = finished
        self.saved: list[tuple[str, dict]] = []

    def load(self, draft_id):
        return {"facts": self.facts, "student_id": "s9" if self.finished else None}

    def check(self, step, value, facts):
        if step == "goals" and value["lead"] not in GOALS:
            return None, f"unknown goal {value['lead']!r}"
        if step == "background" and not 1 <= value["semester"] <= 8:
            return None, "semester must be 1 to 8"
        if step == "time" and not 1 <= value["hours_per_week"] <= 40:
            return None, "hours must be 1 to 40"
        return value, None

    def save(self, draft_id, step, value):
        self.saved.append((step, value))
        self.facts[step] = {"value": value, "source": "you_said"}


@pytest.fixture
def draft(monkeypatch):
    d = FakeDraft()
    monkeypatch.setattr(U, "_load", d.load)
    monkeypatch.setattr(U, "_check", d.check)
    monkeypatch.setattr(U, "_save", d.save)
    return d


def ctx(**kw):
    base = dict(sid=None, draft_id="d1", untrusted=False, actions=[], staged=[], lane="talk")
    base.update(kw)
    return SimpleNamespace(**base)


def args(goal=None, programme=None, semesters_done=None, hours_per_week=None):
    return {"goal": goal, "programme": programme, "semesters_done": semesters_done, "hours_per_week": hours_per_week}


def commit(c):
    for _, write in c.staged:
        write()


def test_schema_matches_04h():
    p = U.TOOL["parameters"]
    assert U.TOOL["name"] == "update_profile" and U.TOOL["strict"] is True
    assert p["required"] == ["goal", "programme", "semesters_done", "hours_per_week"]
    assert p["additionalProperties"] is False
    assert p["properties"]["goal"] == {"type": ["string", "null"]}
    assert p["properties"]["programme"] == {"type": ["string", "null"], "enum": ["cse", "aids", "me", "econ", None]}
    assert p["properties"]["semesters_done"] == {"type": ["integer", "null"], "minimum": 0, "maximum": 8}
    assert p["properties"]["hours_per_week"] == {"type": ["integer", "null"], "minimum": 0, "maximum": 60}
    assert U.LANES == ("main", "talk") and U.ON_UNTRUSTED is False and U.STATUS == "Saving that"


def test_saves_are_staged_until_the_turn_commits(draft):
    c = ctx()
    out = U.run(c, args(goal="goal_software_engineer", hours_per_week=6))
    assert out == {"saved": ["goal", "hours_per_week"], "missing": ["programme", "semesters_done"]}
    assert draft.saved == []
    commit(c)
    assert draft.saved == [("goals", {"lead": "goal_software_engineer", "others": []}),
                           ("time", {"hours_per_week": 6, "session_minutes": 30, "learn_by": []})]


def test_programme_waits_for_its_semester(draft):
    c = ctx()
    out = U.run(c, args(programme="cse"))
    assert out == {"saved": [], "missing": ["goal", "programme", "semesters_done", "hours_per_week"]}
    assert c.staged == []


def test_programme_and_semester_save_together_and_keep_draft_extras(draft):
    draft.facts["background"] = {"value": {"programme": U.COVERED["me"], "semester": 2, "not_passed": ["MEX01"],
                                           "grades": {}, "cgpa": None}}
    c = ctx()
    out = U.run(c, args(programme="cse", semesters_done=3))
    assert out["saved"] == ["programme", "semesters_done"]
    commit(c)
    assert draft.saved == [("background", {"programme": U.COVERED["cse"], "semester": 4, "not_passed": [],
                                           "grades": {}, "cgpa": None})]


def test_semester_alone_uses_the_draft_programme(draft):
    draft.facts["background"] = {"value": {"programme": U.COVERED["cse"], "semester": 2, "not_passed": ["CSX01"],
                                           "grades": {}, "cgpa": 7.5}}
    c = ctx()
    assert U.run(c, args(semesters_done=1))["saved"] == ["semesters_done"]
    commit(c)
    assert draft.saved[0][1]["not_passed"] == ["CSX01"] and draft.saved[0][1]["cgpa"] == 7.5


def test_hours_keep_the_draft_session_length(draft):
    draft.facts["time"] = {"value": {"hours_per_week": 4, "session_minutes": 45, "learn_by": ["reading"]}}
    c = ctx()
    U.run(c, args(hours_per_week=10))
    commit(c)
    assert draft.saved == [("time", {"hours_per_week": 10, "session_minutes": 45, "learn_by": ["reading"]})]


def test_uncovered_programme_and_bad_values_are_rejected_by_field(draft):
    c = ctx()
    out = U.run(c, args(goal="goal_astronaut", programme="econ", semesters_done=2, hours_per_week=50))
    assert out["saved"] == []
    assert set(out["rejected"]) == {"goal", "programme", "hours_per_week"}
    assert "covered" in out["rejected"]["programme"]
    assert c.staged == []


def test_already_known_fields_are_not_missing(draft):
    draft.facts = {"goals": {"value": {"lead": "goal_data_scientist", "others": []}},
                   "background": {"value": {"programme": U.COVERED["cse"], "semester": 3}},
                   "time": {"value": {"hours_per_week": 5, "session_minutes": 30}}}
    assert U.run(ctx(), args()) == {"saved": [], "missing": []}


def test_not_sure_goal_counts_as_missing(draft):
    draft.facts = {"goals": {"value": {"lead": "not_sure", "others": []}}}
    assert "goal" in U.run(ctx(), args())["missing"]


def test_a_student_with_a_profile_is_unsupported(draft):
    out = U.run(ctx(draft_id=None, sid="s1", lane="main"), args(goal="goal_software_engineer"))
    assert out == {"error": "unsupported", "detail": {"supported": ["propose_change"]}}
    draft.finished = True
    assert U.run(ctx(), args(hours_per_week=5))["error"] == "unsupported"


def test_untrusted_and_wrong_lane(draft):
    assert U.run(ctx(untrusted=True), args(hours_per_week=5))["error"] == "refused"
    assert U.run(ctx(lane="side"), args(hours_per_week=5))["error"] == "not_found"


def test_real_onboarding_draft(client):
    """Against the real draft, engine and graph: the staged write lands only at commit, through onboarding's check."""
    d = client.post("/api/onboarding").json()["id"]
    c = ctx(draft_id=d)
    out = U.run(c, args(goal="GOAL_SDE", programme="cse", semesters_done=2, hours_per_week=6))
    assert out == {"saved": ["goal", "programme", "semesters_done", "hours_per_week"], "missing": []}
    assert client.get(f"/api/onboarding/{d}").json()["facts"] == {}
    commit(c)
    facts = client.get(f"/api/onboarding/{d}").json()["facts"]
    assert facts["goals"]["value"]["lead"] == "GOAL_SDE"
    assert facts["background"]["value"]["programme"] == U.COVERED["cse"] and facts["background"]["value"]["semester"] == 3
    assert facts["time"]["value"]["hours_per_week"] == 6
    bad = U.run(ctx(draft_id=d), args(goal="GOAL_NOPE", hours_per_week=50))
    assert set(bad["rejected"]) == {"goal", "hours_per_week"} and bad["saved"] == []
