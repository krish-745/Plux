"""T137 on the live store: a due review is logged in Postgres, and replay rebuilds the same rows.
Skips cleanly when Postgres is down (the `client` fixture skips)."""

from experiments.prototype_1_3 import daily_review as dr
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import EvidenceEvent
from prototype.api.engine import world

SID = "S028"


def _ev(topic, score, day, item):
    return EvidenceEvent(
        event_id=0, student_id=SID, node_id=topic, item_id=item, signal_type="active_exercise", raw_score=score,
        timestamp_days=day, time_spent_mins=12, expected_time_mins=10,
    )


def test_a_due_review_is_logged_and_replay_rebuilds_it(client):
    settings.use("d017")
    try:
        st = world().store
        topic = sorted(st.kg.micro)[0]
        for n in range(60):
            st.append_event(_ev(topic, 100, 0.01 * n, f"{topic}:q{n % 3}"))
            if st.state(SID, topic).proficiency_demonstrated:
                break
        assert st.state(SID, topic).proficiency_demonstrated
        due = st.state(SID, topic).next_review_day
        assert [i.topic for i in dr.review_queue(st, SID, due)][:1] == [topic]
        st.append_event(_ev(topic, 0, due, f"{topic}:q0"))  # a failed review
        rows = dr.review_log(st, SID)
        assert len(rows) == 1 and rows[0].outcome == "fail" and rows[0].step_after == 0
        assert len(dr.weak_to_checked(st, SID)) == 1
        states = {k: v.model_dump_json() for k, v in st.states(SID).items()}
        st.replay(SID)
        st.replay(SID)
        assert dr.review_log(st, SID) == rows
        assert {k: v.model_dump_json() for k, v in st.states(SID).items()} == states
    finally:
        settings.use("baseline")
