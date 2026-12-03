"""Verify show_cards against the API's Postgres-backed engine and flag log."""
from __future__ import annotations

from experiments.prototype_1_3.schemas import EvidenceEvent
from prototype.api import db, engine, flags, views
from prototype.api.plux import tools


def test_show_cards_reads_postgres_progress_without_writing(client):
    client.post("/api/admin/reset").raise_for_status()
    sid = "S028"
    world = engine.world()
    goal = world.kg.goals[world.profile(sid).goal_id]
    topic = next(iter(goal.targets))
    held = "d8a-held-check"

    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO p1_flag_events (student_id, question_id, kind, generated) VALUES (%s, %s, 'flag', true)",
            (sid, held),
        )
    for day, question in ((1, "d8a-counted-check"), (2, held)):
        world.store.append_event(EvidenceEvent(
            event_id=0, student_id=sid, node_id=topic, item_id=f"quiz_{question}__{topic}",
            signal_type="diagnostic_quiz", timestamp_days=day, raw_score=100, time_spent_mins=10,
        ))
    world.set_clock(sid, 2)

    def snapshot():
        return (world.store.events(sid), world.store.states(sid), world.latest(sid),
                world.clock(sid), flags.held_questions(sid))

    before = snapshot()
    readiness = views.readiness(world, sid)
    ctx = tools.Ctx(student_id=sid, lane="main", untrusted=False, page={}, memories=[])
    result = tools.run("show_cards", {}, ctx)

    assert result["shown"] == list(goal.targets)
    assert result["tally"] == {
        "goal": readiness["goal"], "total": readiness["topics"], "proven": readiness["proven"],
        "practising": readiness["practising"] - readiness["proven"],
        "not_started": readiness["topics"] - readiness["practising"],
    }
    assert world.states(sid)[topic].assessments_taken == 1
    assert next(card for card in result["cards"] if card["id"] == topic) == {
        "id": topic, "state": "practising", "last_check_day": 1,
        "next_check_day": None, "check_due": False,
    }
    assert snapshot() == before
    assert not ctx.staged
