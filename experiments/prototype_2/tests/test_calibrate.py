"""Question calibration (ARCHITECTURE.md section 12): frozen seeds, the nightly batch, versions and exact replays."""

from __future__ import annotations

from datetime import timedelta

import pytest

from experiments.prototype_2 import calibrate, store
from experiments.prototype_2.calibrate import Answer, item_update
from experiments.prototype_2.config import Config
from experiments.prototype_2.engine import Engine, replay
from experiments.prototype_2.evidence import AnswerEvent
from experiments.prototype_2.prior import CourseGrade

from .conftest import T0

CFG = Config()


def strong(theta=2.0, var=0.2, y=0.0):
    return Answer(theta, var, y, 1.0, 1.0, 0.02)


# -- the math -------------------------------------------------------------------------------------------------------

def test_strong_students_failing_make_a_question_harder():
    b, v = item_update(0.0, 1.0, [strong(y=0.0)] * 5, CFG)
    assert b > 0.5 and v < 1.0


def test_weak_students_passing_make_a_question_easier():
    b, _ = item_update(0.0, 1.0, [strong(theta=-2.0, y=1.0)] * 5, CFG)
    assert b < -0.5


def test_unsure_questions_move_more_than_sure_ones():
    unsure, _ = item_update(0.0, 1.0, [strong()] * 3, CFG)
    sure, _ = item_update(0.0, 0.05, [strong()] * 3, CFG)
    assert unsure > sure > 0


def test_an_unsure_student_says_less_about_the_question():
    from_sure, _ = item_update(0.0, 1.0, [strong(var=0.05)] * 3, CFG)
    from_unsure, _ = item_update(0.0, 1.0, [strong(var=1.5)] * 3, CFG)
    assert from_sure > from_unsure > 0


def test_no_answers_change_nothing_and_one_run_is_capped():
    assert item_update(0.7, 0.4, [], CFG) == (0.7, 0.4)
    b, _ = item_update(0.0, 50.0, [strong(theta=6.0)] * 200, CFG)
    assert b == pytest.approx(CFG.item_max_shift)


def test_order_does_not_matter():
    xs = [strong(y=float(i % 2), theta=i / 3) for i in range(9)]
    assert item_update(0.0, 1.0, xs, CFG) == pytest.approx(item_update(0.0, 1.0, xs[::-1], CFG))


def test_anchor_keeps_the_bank_mean_on_the_seeds():
    rows = {"a": (1.0, 1, 1), "b": (0.0, 1, 0), "c": (0.0, 1, 0), "d": (-0.2, 1, 0)}
    seeds = {"a": 0.0, "b": 0.0, "c": 0.0, "d": -0.2}
    out, shift = calibrate.anchor(rows, seeds)
    assert shift == pytest.approx(0.25)
    assert sum(b - seeds[q] for q, (b, _, _) in out.items()) == pytest.approx(0.0)
    assert out["a"][0] - out["b"][0] == pytest.approx(1.0)  # questions move against each other, not together


# -- on Postgres ----------------------------------------------------------------------------------------------------

def _fail_strong(eng, bank, q, students=8):
    for i in range(students):
        sid = f"strong{i}"
        eng.set_grades(sid, [CourseGrade(bank["course"], 0.95, T0 - timedelta(days=10))])
        eng.on_event(AnswerEvent(f"{sid}-x", sid, q, False, T0 + timedelta(minutes=i)))


def test_every_question_is_seeded_once_and_the_seed_never_changes(pg, bank):
    Engine(pg)
    n_q = pg.execute("SELECT count(*) FROM kg_questions q JOIN kg_nodes n ON n.id = q.id AND n.kind = 'question'"
                     ).fetchone()[0]
    assert pg.execute("SELECT count(*) FROM p2_item_seed").fetchone()[0] == n_q
    q = bank["open"][0]
    pg.execute("UPDATE p2_item_seed SET prior_b = 2.5 WHERE question_id = %s", (q,))  # as if the rank had shifted
    pg.commit()
    assert store.seed_items(pg, CFG) == 0  # a later seeding never overwrites
    eng = Engine(pg)
    eng.on_event(AnswerEvent("e1", "s", q, True, T0))
    assert pg.execute("SELECT b, item_version FROM p2_answer_log").fetchone() == (2.5, 1)


def test_nothing_to_do_without_new_answers(pg, bank):
    Engine(pg)
    assert calibrate.run(pg)["action"] == "skipped"
    eng = Engine(pg)
    eng.on_event(AnswerEvent("e1", "s", bank["open"][0], True, T0))
    assert calibrate.run(pg)["action"] == "adopted"
    assert calibrate.run(pg)["action"] == "skipped"  # the same answers are never counted twice


def test_a_question_strong_students_fail_gets_harder_in_the_next_version(pg, bank):
    eng = Engine(pg)
    q = bank["open"][0]
    seed = store.item_seeds(pg)[q]
    _fail_strong(eng, bank, q)
    out = calibrate.run(pg)
    assert out["action"] == "adopted" and out["version"] == 2 and out["questions_updated"] == 1
    rows, meta = store.item_version(pg, 2)
    b, var, n = rows[q]
    assert b > seed + 0.3 and var < CFG.item_var0 and n == 8
    seeds = store.item_seeds(pg)
    assert sum(b - seeds[k] for k, (b, _, _) in rows.items()) == pytest.approx(0.0, abs=1e-6)
    other = bank["open"][-1]
    assert rows[other][0] == pytest.approx(seeds[other] - out["anchor_shift"])  # untouched but for the anchor
    assert pg.execute("SELECT version FROM p2_item_version WHERE active").fetchone()[0] == 2


def test_a_new_engine_uses_the_new_version_and_the_log_says_so(pg, bank):
    eng = Engine(pg)
    q = bank["open"][0]
    _fail_strong(eng, bank, q)
    calibrate.run(pg)
    new_b = store.item_version(pg, 2)[0][q][0]
    eng2 = Engine(pg)
    eng2.on_event(AnswerEvent("late", "s", q, True, T0 + timedelta(days=1)))
    assert pg.execute("SELECT b, item_version FROM p2_answer_log WHERE event_id = 'late'").fetchone() == \
        (pytest.approx(new_b, abs=1e-6), 2)


def test_replay_stays_exact_across_versions(pg, bank):
    eng = Engine(pg)
    q = bank["open"][0]
    at = T0
    for i, qq in enumerate(bank["open"][:4]):
        eng.on_event(AnswerEvent(f"a{i}", "s", qq, i != 2, at))
        at += timedelta(hours=5)
    _fail_strong(eng, bank, q)
    calibrate.run(pg)
    eng2 = Engine(pg)
    for i, qq in enumerate(bank["open"][:4]):
        eng2.on_event(AnswerEvent(f"b{i}", "s", qq, True, at + timedelta(days=1, hours=i)))
    versions = {r[0] for r in pg.execute("SELECT item_version FROM p2_answer_log WHERE student_id = 's'")}
    assert versions == {1, 2}
    stored = store.load_states(pg, "s")
    assert replay(pg, "s") == stored
