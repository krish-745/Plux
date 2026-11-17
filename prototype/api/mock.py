"""The timed mock test (PS 2.4: timed mock tests as goal-level mastery evidence).

One auto-graded question from each of up to 8 topics in this week's plan, practised topics first, 15 minutes.
Graded on the server like any answer; recorded as `final_exam` evidence (the engine's heaviest signal), so a pass
moves the estimate more than a practice answer, and one re-plan follows. Questions already answered this week, and
questions without an answer key, are never picked, so the test is fresh and fully checkable.
"""

from __future__ import annotations

from prototype.api import kg_read, views

SIZE = 8
MINUTES = 15


def build(w, sid: str) -> dict:
    wk = views.week(w, sid)
    done = views.answered_this_week(w, sid)
    states = w.states(sid)
    blocks = sorted((b for b in wk["blocks"] if b["assessed"]),
                    key=lambda b: (0 if states.get(b["topic"]) and states[b["topic"]].assessments_taken else 1))
    qs = []
    for b in blocks:
        for it in b["items"]:
            if it["activity"] not in views.ASSESSED or views.is_done(it["id"], done):
                continue
            pub = kg_read.item_public(it["id"])
            if not pub or kg_read.key_for(pub["question_id"]) is None:
                continue
            qs.append({**pub, "topic": b["topic"], "topic_name": b["topic_name"]})
            break
        if len(qs) >= SIZE:
            break
    return {"minutes": MINUTES, "questions": qs, "ready": len(qs) >= 3,
            "why": None if len(qs) >= 3 else "A mock test needs at least 3 fresh questions across this week's topics."}
