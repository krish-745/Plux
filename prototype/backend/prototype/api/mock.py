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


def _gradable(item_id: str) -> dict | None:
    pub = kg_read.item_public(item_id)
    k = kg_read.key_for(pub["question_id"]) if pub and pub.get("gradable") else None
    return pub if k is not None and k[0].correct is not None else None  # only what the server grades for certain


def _from_week(b: dict, done: set[str]) -> dict | None:
    """The first of the block's own assessed items not answered this week."""
    for it in b["items"]:
        if it["activity"] in views.ASSESSED and not views.is_done(it["id"], done) and (pub := _gradable(it["id"])):
            return {**pub, "topic": b["topic"], "topic_name": b["topic_name"], "_item": it}
    return None


def _from_bank(w, sid: str, b: dict, done: set[str]) -> dict | None:
    """6.4 (1 Dec, the journey run): a student who answered every item of a practised topic left the mock nothing to
    ask, so it stayed locked while saying '3 so far'. Then a fresh question on the same topic comes from the bank,
    as a quiz item of that topic, so it is graded and recorded the same way."""
    from prototype.api import retrieve

    graph = retrieve.skill_graph(b["topic"])
    if graph is None:
        return None
    seen = [x[2:] for x in done if x.startswith("q:")]
    for row in retrieve.questions_for(graph, b["topic"], exclude=seen, limit=10, with_sources=False):
        item_id = f"quiz_{row['id']}__{b['topic']}"
        if (pub := _gradable(item_id)):
            return {**pub, "topic": b["topic"], "topic_name": b["topic_name"],
                    "_item": {"id": item_id, "activity": "quiz_item", "minutes": pub.get("minutes") or 3}}
    return None


def _practised_this_week(w, sid: str) -> set[str]:
    """Topics with practice evidence since this week began, whether or not they are still in the week: after weak
    answers the plan reshuffles the week and a practised topic can leave it (6.4, 1 Dec: the weak twin practised 3
    topics and the mock stayed locked at '2 so far'). The onboarding check's own questions don't count as practice."""
    import json

    from prototype.api import db

    check: set[str] = set()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT check_state FROM p1_onboarding WHERE student_id = %s", (sid,))
            for r in cur.fetchall():
                cs = r["check_state"] or {}
                cs = json.loads(cs) if isinstance(cs, str) else cs
                check |= {a.get("item_id") for a in cs.get("asked", []) if isinstance(a, dict)}
    except Exception:  # noqa: BLE001 - no onboarding record (a seed student): nothing to leave out
        pass
    start = views.week_start(w.clock(sid))
    return {e.node_id for e in w.store.events(sid) if e.timestamp_days >= start and e.item_id not in check}


def public(test: dict) -> dict:
    """The mock as the student sees it: without each question's internal item record."""
    return {**test, "questions": [{k: v for k, v in q.items() if k != "_item"} for q in test["questions"]]}


def build(w, sid: str) -> dict:
    wk = views.week(w, sid)
    done = views.answered_this_week(w, sid)
    states = w.states(sid)
    practised = lambda t: bool(states.get(t) and states[t].assessments_taken)  # noqa: E731
    blocks = [b for b in wk["blocks"] if b["assessed"] and practised(b["topic"])]
    qs = []
    for b in blocks:
        q = _from_week(b, done) or _from_bank(w, sid, b, done)
        if q is not None:
            qs.append(q)
        if len(qs) >= SIZE:
            break
    if len(qs) < SIZE:  # 6.4: a topic's bank can run out (5 questions, all answered in practice): the mock then also
        from prototype.api.explain import topic_name  # asks about other topics already tested (the check, earlier weeks)

        asked = {q["topic"] for q in qs}
        week_topics = {b["topic"] for b in blocks}
        others = sorted((t for t, s in states.items() if s.assessments_taken and t not in week_topics and t not in asked),
                        key=lambda t: -states[t].assessments_taken)
        for t in others:
            q = _from_bank(w, sid, {"topic": t, "topic_name": topic_name(t)}, done)
            if q is not None:
                qs.append(q)
            if len(qs) >= SIZE:
                break
    n = len({b["topic"] for b in blocks} | _practised_this_week(w, sid))
    ready = n >= MIN_PRACTISED and len(qs) >= MIN_PRACTISED  # the gate stays: 3 topics practised this week
    why = None if ready else (
        f"The mock test unlocks once you've practised {MIN_PRACTISED} of this week's topics ({n} so far)."
        if n < MIN_PRACTISED else
        "You've answered every question we have on the topics you practised, so there's nothing fresh to test yet. "
        "Practise another topic and the mock opens.")
    return {"minutes": MINUTES, "questions": qs if ready else [], "ready": ready, "practised": n,
            "needs": MIN_PRACTISED, "why": why}
