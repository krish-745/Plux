from dataclasses import replace

import pytest

from prototype.api.engine2 import evidence, mastery, memory
from prototype.api.engine2.engine import Engine

from .test_replay import answer_events


def test_evidence_factors_stored_per_row(shadow_db):
    event = replace(answer_events(shadow_db)[0], source="generated", mode="M5", hints=2,
                    confidence=1, expected_time_s=100, time_spent_s=300)
    engine = Engine(shadow_db)
    engine.on_event(event)
    factors = shadow_db.execute(
        """SELECT w_source, w_mode, hints, f_time, f_conf, t_skill, w, weight
           FROM p2_answer_log JOIN p2_evidence_factors ON evidence_id = id WHERE event_id = %s""",
        (event.event_id,),
    ).fetchall()
    assert len(factors) == len(engine.kg.tags(event.question_id))
    for source, mode, hints, time, confidence, share, weight, stored in factors:
        assert (source, mode, hints, time, confidence) == pytest.approx((.5, .3, 2, .85, .6))
        assert weight == pytest.approx(source * mode * .7**hints * time * confidence * share)
        assert stored == pytest.approx(weight)


def test_live_conversation_question_w_le_0_3_never_proves(shadow_db):
    engine = Engine(shadow_db)
    event = replace(answer_events(shadow_db)[0], source="conversation")
    for obs in engine.core.observations(event):
        assert obs.w <= .3 and not obs.passed
        before = mastery.SkillState(event.student_id, obs.skill_id, 8, .1, 0,
                                    passed_items=("already-1", "already-2"), status=mastery.PRACTISING)
        after, _ = engine.core.step(before, obs, event.at, True, memory.Fsrs(memory.DEFAULT_WEIGHTS))
        assert after.status == mastery.PRACTISING


def test_a_later_pass_cannot_add_a_missed_item_to_proof(shadow_db):
    engine = Engine(shadow_db)
    event = answer_events(shadow_db)[0]
    engine.on_event(replace(event, correct=False))
    skills, units = engine.record(replace(event, event_id="later-pass"))
    assert skills and units
    for state in skills + [s for s, _ in units]:
        assert state.n_answers == 2
        assert event.question_id not in state.passed_items
