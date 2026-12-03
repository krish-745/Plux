"""D8a: show_cards reads progress from the engine, read only. States and the tally come from views.proof_state and
views.readiness, so a seeded student's numbers must match the engine's own. Needs the test database (the `client`
fixture of prototype/api/tests builds the engine world); run it through run-tests.sh like the API tests."""
from __future__ import annotations

import pytest

from prototype.api.plux import lanes, tools
from prototype.api.tests.conftest import client  # noqa: F401  (fixture)

SID = "S028"


@pytest.fixture()
def seeded(client):
    from prototype.api import engine

    client.post("/api/admin/reset")
    client.post(f"/api/sim/{SID}/week", json={"quality": "strong"})
    client.post(f"/api/sim/{SID}/week", json={"quality": "strong"})
    return engine.world()


def _ctx():
    return tools.Ctx(student_id=SID, lane="main", untrusted=False, page={}, memories=[])


def test_tally_matches_readiness(seeded):
    from prototype.api import views

    r = views.readiness(seeded, SID)
    out = tools.run("show_cards", {"ids": None, "around": None}, _ctx())
    t = out["tally"]
    assert t["total"] == r["topics"] and t["proven"] == r["proven"]
    assert t["proven"] + t["practising"] == r["practising"]
    assert t["proven"] + t["practising"] + t["not_started"] == t["total"]
    assert t["proven"] + t["practising"] > 0  # the seeded student has real evidence
    assert out["shown"] == list(seeded.kg.goals[seeded.profile(SID).goal_id].targets)
    assert len(out["cards"]) == len(out["shown"])


def test_card_states_match_the_engine(seeded):
    from prototype.api import views

    states, now = seeded.states(SID), seeded.clock(SID)
    c = _ctx()
    ids = [t for t, s in states.items() if s.assessments_taken > 0][:4] + \
          [t for t, s in states.items() if s.assessments_taken == 0][:2]
    out = tools.run("show_cards", {"ids": [i for i in ids if tools.kgdata.known(i)], "around": None}, c)
    assert "tally" not in out  # a tally only when no ids and no around
    for card in out["cards"]:
        s = states[card["id"]]
        want = views.proof_state(s, s.assessments_taken > 0, False, now)
        want = {"review_due": "proven", "you_said_so": "not_started"}.get(want, want)
        assert card["state"] == want
        if s.assessments_taken:
            assert card["last_check_day"] == round(s.last_timestamp_days, 2)
        else:
            assert card["last_check_day"] is None and card["next_check_day"] is None
        if s.proficiency_demonstrated:
            assert card["next_check_day"] == s.next_review_day


def test_nothing_is_written(seeded):
    before = len(seeded.store.events(SID)), seeded.clock(SID)
    c = _ctx()
    tools.run("show_cards", {"ids": None, "around": None}, c)
    assert c.staged == [] and c.rehearsed == []
    assert (len(seeded.store.events(SID)), seeded.clock(SID)) == before


def test_agent_path_offers_it_and_description_says_how_am_i_doing(monkeypatch):
    monkeypatch.setenv(lanes.AGENT_FLAG, "1")
    assert "show_cards" in lanes.agent_offered("main")
    d = next(t for t in tools.TOOLS if t["function"]["name"] == "show_cards")["function"]["description"]
    assert "how am I doing" in d and "tally" in d
