"""GET /pass: interests are the cards a student claimed at onboarding; teach is their strongest proven card, else null."""

from __future__ import annotations

from prototype.api import main, views


def _row(card, state, *, claimed=None, said=False, bar=None, for_goal=False):
    return {"card": card, "state": state, "claimed_level": claimed, "evidence_source": "you said" if said else None,
            "bar": {"value": bar} if bar is not None else None, "for_goal": for_goal,
            "progress": {"evidence": f"{card} evidence"}}


def test_interests_are_claimed_cards_and_teach_is_the_strongest_proven(monkeypatch):
    rows = [_row("graphs", "proven", bar=0.81), _row("arrays", "proven", claimed=2, bar=0.93),
            _row("recursion", "you_said_so", claimed=3), _row("pitching", "you_said_so", said=True),
            _row("networks", "practising", bar=0.6), _row("not_a_card", "proven", claimed=3, bar=0.99)]
    monkeypatch.setattr(views, "model", lambda w, sid: {"topics": rows})
    out = main._pass_cards(None, "s")
    assert [x["card"] for x in out["interests"]] == ["recursion", "arrays", "pitching"]
    assert out["teach"]["card"] == "arrays" and out["teach"]["proven"] and out["teach"]["name"] == "Arrays"


def test_nothing_proven_means_no_teach_card(monkeypatch):
    monkeypatch.setattr(views, "model", lambda w, sid: {"topics": [_row("graphs", "practising", bar=0.7)]})
    assert main._pass_cards(None, "s") == {"interests": [], "teach": None}


def test_the_pass_route_carries_interests_and_teach(client):
    for sid in [s["id"] for s in client.get("/api/students").json()[:3]]:
        r = client.get(f"/api/students/{sid}/pass")
        if r.status_code == 404:
            continue
        p = r.json()
        assert isinstance(p["interests"], list) and "could_teach" in p
        assert p["teach"] is None or p["teach"]["proven"] is True
        assert not {"learns_by", "preferences"} & {k for x in p["interests"] for k in x}
