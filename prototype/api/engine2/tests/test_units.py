from dataclasses import replace
from hashlib import sha256

import pytest

from prototype.api.engine2 import store, units
from prototype.api.engine2.engine import Engine, replay

from .conftest import isolated_db
from .test_replay import answer_events


def test_unit_id_is_hash_of_sorted_members():
    assert units.unit_id(("b", "a")) == sha256(b"a,b").hexdigest()
    assert units.unit_id(("b", "a")) == units.unit_id(("a", "b"))
    assert units.unit_id(("a",)) != units.unit_id(("a", "b"))


def test_unit_state_updates_once_and_replays(shadow_db):
    engine = Engine(shadow_db)
    event = answer_events(shadow_db)[0]
    tags = [skill for skill, w in engine.kg.tags(event.question_id).items() if w > 0]
    assert len(tags) >= 2
    unit = units.Unit(units.unit_id(tags), "Test unit", tuple(sorted(tags)), (event.question_id,))
    engine.kg._units = {skill: unit for skill in tags}
    engine.on_event(event)
    engine.on_event(replace(event, event_id="second-attempt", attempt=2))
    live = store.load_states(shadow_db, event.student_id, unit=True)
    assert set(live) == {unit.id}
    state = live[unit.id]
    assert state.n_answers == 1 and state.passed_items == (event.question_id,)
    assert state.b_ref == pytest.approx(engine.core.items.b(event.question_id))
    assert replay(shadow_db, event.student_id, unit=True) == live


def test_single_skill_units_do_not_change_skill_updates(shadow_db):
    with isolated_db() as other:
        grouped, singleton = Engine(shadow_db), Engine(other)
        singleton.core.cfg = replace(singleton.core.cfg, practice_units=False)
        event = answer_events(shadow_db)[0]
        assert grouped.on_event(event) == singleton.on_event(event)
        live = store.load_states(other, event.student_id, unit=True)
        assert set(live) == {units.unit_id((skill,)) for skill in singleton.kg.tags(event.question_id)}
        assert replay(other, event.student_id, unit=True) == live
