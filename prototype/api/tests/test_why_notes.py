"""B-2d.5 (R7): plan and "why" answers cite notes. A why-answer about a topic carries the notes behind it and their
sources, through the same search an explanation uses; with no note it still answers, without a citation."""

from __future__ import annotations

import pytest

from prototype.api import retrieval_port

MARKER = {"id": "n_marker", "text": "MARKER note text", "note_id": "n_marker", "graph": "cs", "pages": [3],
          "rank": 1.0, "sources": [{"kind": "note", "label": "CSX01 notes · p. 3", "url": None, "recorded": True}]}


@pytest.fixture(autouse=True)
def _db(client):
    yield


def _setup(client):
    from prototype.api import engine, views

    w = engine.world()
    sid = client.get("/api/students").json()[0]["id"]
    step = views.today(w, sid, 30)["step"]
    return w, sid, step


def test_why_is_this_next_carries_the_topics_notes_and_sources(client, monkeypatch):
    from prototype.api import professor

    w, sid, step = _setup(client)
    if step is None:
        pytest.skip("the seeded student has no next step")
    asked = []
    monkeypatch.setattr(retrieval_port, "passages", lambda student, text, k=5, **kw: asked.append(text) or [MARKER])
    t = professor.Turn(sid=sid, session="s", text="why is this next in my plan?", intent="why_recommended")
    professor.handle(w, t)
    assert t.facts["notes"] == ["MARKER note text"]
    assert t.sources == MARKER["sources"]
    # the search asks about the topic the answer is about: the next step, or a topic the message named
    about = (t.facts.get("topic") or {}).get("id") or (t.facts.get("next_step") or {}).get("topic")
    assert asked and about and professor.topic_name(about).lower() in asked[0].lower()


def test_why_notes_never_breaks_the_answer(client, monkeypatch):
    from prototype.api import professor

    w, sid, _ = _setup(client)

    def boom(*a, **k):
        raise RuntimeError("search down")

    monkeypatch.setattr(retrieval_port, "passages", boom)
    t = professor.Turn(sid=sid, session="s", text="why?")
    assert professor.why_notes(w, t, ["anything"]) == [] and t.sources == []
    assert professor.why_notes(w, t, []) == []


def test_a_reply_that_cites_a_note_shows_its_source(client, monkeypatch):
    """End to end on the route: the why-answer's sources reach the reply."""
    _, sid, step = _setup(client)
    if step is None:
        pytest.skip("the seeded student has no next step")
    monkeypatch.setattr(retrieval_port, "passages", lambda *a, **k: [MARKER])
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": "why is this next in my plan?"}).json()
    if r.get("intent") != "why_recommended":
        pytest.skip(f"routed to {r.get('intent')}")
    assert r["sources"] and r["sources"][0]["label"] == "CSX01 notes · p. 3"
