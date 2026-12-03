"""T137 on the live store: a due review is logged in Postgres, and replay rebuilds the same rows.
Skips cleanly when Postgres is down (the `client` fixture skips)."""

from experiments.prototype_1_3 import daily_review as dr
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import EvidenceEvent
from prototype.api.engine import world

SID = "S028"


def _ev(sid, topic, score, day, item):
    return EvidenceEvent(
        event_id=0, student_id=sid, node_id=topic, item_id=item, signal_type="active_exercise", raw_score=score,
        timestamp_days=day, time_spent_mins=12, expected_time_mins=10,
    )


def test_a_due_review_is_logged_and_replay_rebuilds_it(client, monkeypatch):
    w = world()
    sid = f"{SID}~daily-review"
    monkeypatch.setattr(settings, "ACTIVE", dict(settings.PRESETS["d017"]))
    st = w.store
    st.add_student(w.profile(SID).model_copy(update={"student_id": sid}))
    st.db.commit()
    try:
        topic = sorted(st.kg.micro)[0]
        for n in range(60):
            st.append_event(_ev(sid, topic, 100, 0.01 * n, f"{topic}:q{n % 3}"))
            if st.state(sid, topic).proficiency_demonstrated:
                break
        assert st.state(sid, topic).proficiency_demonstrated
        due = st.state(sid, topic).next_review_day
        assert [i.topic for i in dr.review_queue(st, sid, due)][:1] == [topic]
        st.append_event(_ev(sid, topic, 0, due, f"{topic}:q0"))
        rows = dr.review_log(st, sid)
        assert len(rows) == 1 and rows[0].outcome == "fail" and rows[0].step_after == 0
        assert len(dr.weak_to_checked(st, sid)) == 1
        states = {k: v.model_dump_json() for k, v in st.states(sid).items()}
        st.replay(sid)
        st.replay(sid)
        assert dr.review_log(st, sid) == rows
        assert {k: v.model_dump_json() for k, v in st.states(sid).items()} == states
    finally:
        dr.clear(st.db, sid)
        w.drop(sid)
