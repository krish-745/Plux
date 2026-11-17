"""The timed mock test (PS 2.4: timed mock tests as goal-level mastery evidence).

One auto-graded question from each of up to 8 practised topics in this week's plan, 20 minutes. Locked until
the student has practised 3 topics. Unanswered questions are not recorded, and a test finished over time counts
at ordinary practice weight, not exam weight.
Graded on the server like any answer; recorded as `final_exam` evidence (the engine's heaviest signal), so a pass
moves the estimate more than a practice answer, and one re-plan follows. Questions already answered this week, and
questions without an answer key, are never picked, so the test is fresh and fully checkable.
"""

from __future__ import annotations

from prototype.api import kg_read, views

SIZE = 8
MINUTES = 20
MIN_PRACTISED = 3  # a mock tests what you practised; before that it is locked


def build(w, sid: str) -> dict:
    wk = views.week(w, sid)
    done = views.answered_this_week(w, sid)
    states = w.states(sid)
    practised = lambda t: bool(states.get(t) and states[t].assessments_taken)  # noqa: E731
    blocks = [b for b in wk["blocks"] if b["assessed"] and practised(b["topic"])]
    qs = []
    for b in blocks:
        for it in b["items"]:
            if it["activity"] not in views.ASSESSED or views.is_done(it["id"], done):
                continue
            pub = kg_read.item_public(it["id"])
            k = kg_read.key_for(pub["question_id"]) if pub and pub.get("gradable") else None
            if k is None or k[0].correct is None:  # only questions the server can grade for certain
                continue
            qs.append({**pub, "topic": b["topic"], "topic_name": b["topic_name"]})
            break
        if len(qs) >= SIZE:
            break
    n = len({b["topic"] for b in blocks})
    ready = len(qs) >= MIN_PRACTISED
    return {"minutes": MINUTES, "questions": qs if ready else [], "ready": ready, "practised": n,
            "needs": MIN_PRACTISED,
            "why": None if ready else f"The mock test unlocks once you've practised {MIN_PRACTISED} of this week's topics "
                                      f"({min(n, MIN_PRACTISED)} so far)."}
