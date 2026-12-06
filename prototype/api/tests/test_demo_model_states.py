"""After a reseed, /model for the walk-through students shows the states their onboarding diagnostic gives, derived
by the engine: a strong diagnostic at the bar proves, a claim with a diagnostic below it is shaky, and an outside card
whose diagnostic proves only some of its skills is in progress."""

from __future__ import annotations


def _cards(client, sid):
    rows = client.get(f"/api/students/{sid}/model").json()["topics"]
    out: dict[str, set[str]] = {"proven": set(), "shaky": set(), "practising": set(), "for_goal": set()}
    for r in rows:
        if r["state"] == "proven":
            out["proven"].add(r["card"])
        elif r["state"] == "practising":
            out["practising"].add(r["card"])
        elif r["state"] == "you_said_so" and r.get("diagnostic_pct") is not None:
            out["shaky"].add(r["card"])
        if r["for_goal"] and r["state"] != "proven":
            out["for_goal"].add(r["card"])
    return out


def test_demo_students_start_with_their_diagnostic_states(client):
    n01 = _cards(client, "N01")
    assert n01["proven"] == {"arrays"}
    assert n01["shaky"] == {"recursion"}
    assert len(n01["for_goal"] - n01["proven"]) >= 2  # goal cards left to prove live

    s037 = _cards(client, "S037")
    assert s037["practising"] == {"framing_a_problem"}  # 78% proves 3 of the card's 5 skills
    assert s037["shaky"] == {"getting_users"}
    assert not s037["proven"]
    assert len(s037["for_goal"]) >= 2
