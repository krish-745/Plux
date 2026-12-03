"""The engine end to end on Postgres, with real questions and skills from stream 4's graph (ARCHITECTURE.md 8)."""

from __future__ import annotations

import itertools
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from experiments.prototype_2 import store
from experiments.prototype_2.config import Config
from experiments.prototype_2.engine import Engine, replay
from experiments.prototype_2.evidence import AggregateEvent, AnswerEvent, Hint
from experiments.prototype_2.prior import CourseGrade

from .conftest import T0

_ids = itertools.count()


def ans(student, q, correct, at, **kw):
    return AnswerEvent(f"ev{next(_ids)}", student, q, correct, at, **kw)


def drill(eng, student, qs, correct, start, step=timedelta(hours=1), limit=None, **kw):
    """Answer `qs` in a loop until Proven or `limit` answers. Returns (answers used or None, last time)."""
    at = start
    for n, q in enumerate(itertools.islice(itertools.cycle(qs), limit or 4 * len(qs)), 1):
        (s,) = [x for x in eng.on_event(ans(student, q, correct, at, **kw))]
        if s.status == "proven":
            return n, at
        at += step
    return None, at


def test_the_database_holds_the_graph_we_pulled(pg):
    """Postgres serves the same KG revision recorded by the local synchronisation."""
    pulled = json.loads((Path(__file__).parents[2] / "kg" / "live" / "SOURCE.json").read_text())["commit"]
    loaded = pg.execute("SELECT commit FROM public.p2_kg_source ORDER BY loaded_at DESC LIMIT 1").fetchone()
    assert loaded and loaded[0] == pulled, "Postgres holds a different graph: run pg_setup.sh"


def test_non_postgres_urls_are_refused(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///x.db")
    with pytest.raises(RuntimeError, match="Postgres only"):
        store.database_url()


def test_versions_are_created_once(pg):
    e1, e2 = Engine(pg), Engine(pg)
    assert (e1.config_version, e1.fsrs_version) == (e2.config_version, e2.fsrs_version) == (1, 1)


def test_old_config_is_versioned_before_attempt_policy_changes(pg, bank):
    old = Config().to_json()
    old.pop("attempt_evidence")
    previous = pg.execute(
        'INSERT INTO p2_config (active, "values") VALUES (true, %s) RETURNING version',
        (json.dumps(old),),
    ).fetchone()[0]
    pg.commit()
    engine = Engine(pg)
    assert not store.config_version(pg, previous).attempt_evidence
    assert engine.cfg.attempt_evidence and engine.config_version != previous


def test_a_clean_student_reaches_proven_and_gets_a_due_date(pg, bank):
    eng = Engine(pg)
    n, at = drill(eng, "s1", bank["open"][-3:], True, T0)
    assert n is not None and n >= 2
    v = eng.read("s1", bank["skill"], at)
    assert v.status == "proven" and v.cautious >= eng.cfg.proven_bar and v.due_at > at
    assert len(v.passed_items) >= 2


def test_a_good_recent_grade_needs_fewer_answers(pg, bank):
    eng = Engine(pg)
    eng.set_grades("graded", [CourseGrade(bank["course"], 0.9, T0 - timedelta(days=30))])
    assert f"grade:{bank['course']}" in eng.read("graded", bank["skill"], T0).prior_source
    with_grade, _ = drill(eng, "graded", bank["open"], True, T0)
    without, _ = drill(eng, "nograde", bank["open"], True, T0)
    assert with_grade < without


def test_hint_before_first_answer_updates_ability_and_requests_a_follow_up(pg, bank):
    eng = Engine(pg)
    skill = bank["skill"]
    initial = eng.read("s", skill, T0).theta
    (hinted,) = eng.on_event(ans("s", bank["mcq"][0], True, T0, hint_events=(Hint(T0),), session_id="first"))
    assert hinted.theta > initial and not hinted.passed_items and hinted.memory is None
    assert not store.calibration_rows(pg, 0)
    assert eng.read("s", skill, T0).due_at == T0 + timedelta(hours=24)
    (same_session,) = eng.on_event(ans("s", bank["mcq"][1], True, hinted.follow_up_at, session_id="first"))
    assert same_session.memory is None and same_session.follow_up_at == hinted.follow_up_at
    (later,) = eng.on_event(ans("s", bank["mcq"][1], True, hinted.follow_up_at, session_id="next"))
    assert later.memory is not None and later.follow_up_at is None and len(later.passed_items) == 1


def test_assisted_attempt_does_not_convert_a_grade_seed_into_observed_memory(pg, bank):
    eng = Engine(pg)
    q = bank["mcq"][0]
    eng.set_grades("s", [CourseGrade(bank["course"], 0.9, T0-timedelta(days=14))])
    (first,) = eng.on_event(ans("s", q, True, T0, hints=1))
    assert first.memory is not None and first.memory_from_course
    (later,) = eng.on_event(ans("s", q, True, first.follow_up_at))
    assert not later.memory_from_course
    assert [r[-1] for r in store.review_rows(pg)] == [True]


def test_a_pure_guesser_on_mcqs_is_never_proven(pg, bank):
    eng = Engine(pg)
    at = T0
    for i, q in enumerate(itertools.islice(itertools.cycle(bank["mcq"]), 60)):
        (s,) = eng.on_event(ans("guesser", q, i % 4 == 0, at))
        assert s.status != "proven"
        at += timedelta(hours=1)
    assert eng.read("guesser", bank["skill"], at).mastery < 0.5


def test_time_alone_makes_a_skill_due_never_unproven(pg, bank):
    eng = Engine(pg)
    _, at = drill(eng, "s", bank["open"][-3:], True, T0)
    far = at + timedelta(days=400)
    v = eng.read("s", bank["skill"], far)
    assert v.status == "due" and v.recall < 0.9
    assert v.var > eng.read("s", bank["skill"], at).var  # forgetting widened the band


def test_a_failed_due_review_sends_it_back_and_clears_passes(pg, bank):
    eng = Engine(pg)
    _, at = drill(eng, "s", bank["open"][-3:], True, T0)
    due = eng.read("s", bank["skill"], at).due_at
    (s,) = eng.on_event(ans("s", bank["open"][0], False, due + timedelta(hours=1)))
    assert s.status == "practising" and s.passed_items == () and s.due_at is None


def test_a_passed_due_review_pushes_the_next_one_later(pg, bank):
    eng = Engine(pg)
    _, at = drill(eng, "s", bank["open"][-3:], True, T0)
    first_due = eng.read("s", bank["skill"], at).due_at
    gap1 = first_due - at
    (s,) = eng.on_event(ans("s", bank["open"][-1], True, first_due + timedelta(hours=1)))
    assert s.status == "proven" and s.due_at - first_due > gap1


def test_a_wrong_answer_before_the_review_is_due_keeps_proven(pg, bank):
    eng = Engine(pg)
    _, at = drill(eng, "s", bank["open"][-3:], True, T0)
    (s,) = eng.on_event(ans("s", bank["open"][0], False, at + timedelta(hours=2)))
    assert s.status == "proven"


def test_rapid_guess_is_ignored_and_retry_is_partial_ability_evidence(pg, bank):
    eng = Engine(pg)
    q = bank["open"][0]
    (before,) = eng.on_event(ans("s", q, True, T0))
    (rapid,) = eng.on_event(ans("s", q, False, T0 + timedelta(hours=1), time_spent_s=1, expected_time_s=100))
    (retry,) = eng.on_event(ans("s", q, False, T0 + timedelta(hours=2), attempt=2))
    assert (rapid.theta, rapid.n_answers, rapid.memory, rapid.passed_items) == (
        before.theta, before.n_answers, before.memory, before.passed_items)
    assert retry.theta < rapid.theta and retry.n_answers == rapid.n_answers + 1
    assert (retry.memory, retry.passed_items) == (before.memory, before.passed_items)
    w = pg.execute("SELECT weight, note FROM p2_answer_log ORDER BY id").fetchall()
    assert [n for _, n in w] == ["", "rapid guess", "retry"] and w[1][0] == 0 and 0 < w[2][0] < 1


def test_correct_retry_requests_short_follow_up_and_later_recall_updates_memory(pg, bank):
    eng = Engine(pg)
    skill = bank["skill"]
    _, at = drill(eng, "s", bank["open"][-3:], True, T0)
    due = eng.read("s", skill, at).due_at
    q = bank["mcq"][0]
    (miss,) = eng.on_event(ans("s", q, False, due, session_id="review"))
    (retry,) = eng.on_event(ans("s", q, True, due+timedelta(minutes=1), attempt=2, session_id="review"))
    assert retry.status == "practising" and not retry.passed_items
    assert retry.theta > miss.theta and retry.memory == miss.memory
    assert retry.follow_up_at == due + timedelta(days=1, minutes=1)
    assert replay(pg, "s")[skill] == store.load_states(pg, "s")[skill] == retry
    restarted = Engine(pg)
    assert restarted.read("s", skill, due).due_at == retry.follow_up_at
    (later,) = restarted.on_event(ans("s", q, True, retry.follow_up_at, session_id="follow-up"))
    assert later.memory.last_review_at == retry.follow_up_at and later.follow_up_at is None
    assert later.passed_items == (q,)


def test_repeated_misses_use_distinct_unassisted_questions(pg, bank):
    eng = Engine(pg)
    a, b = bank["mcq"][:2]
    eng.on_event(ans("s", a, False, T0))
    eng.on_event(ans("s", a, False, T0+timedelta(minutes=1), attempt=2))
    eng.on_event(ans("s", b, False, T0+timedelta(minutes=2), hints=1))
    v = eng.read("s", bank["skill"], T0 + timedelta(minutes=2))
    assert v.missed_items == (a,)
    eng.on_event(ans("s", b, False, T0+timedelta(days=1)))
    assert eng.read("s", bank["skill"], T0+timedelta(days=1)).missed_items == (a, b)


def test_only_the_first_answer_of_a_day_is_a_review(pg, bank):
    eng = Engine(pg)
    for h in range(3):
        eng.on_event(ans("s", bank["open"][h], True, T0 + timedelta(hours=h)))
    eng.on_event(ans("s", bank["open"][3], True, T0 + timedelta(days=1)))
    flags = [r[0] for r in pg.execute("SELECT fsrs_review FROM p2_answer_log ORDER BY id")]
    assert flags == [True, False, False, True]


def test_a_question_on_two_skills_updates_both_by_tag_weight(pg, bank):
    eng = Engine(pg)
    states = eng.on_event(ans("s", bank["multi_tag_question"], True, T0))
    tags = eng.kg.tags(bank["multi_tag_question"])
    assert sorted(s.skill_id for s in states) == sorted(tags)
    rows = dict(pg.execute("SELECT skill_id, weight FROM p2_answer_log").fetchall())
    assert rows == pytest.approx(tags)


def test_a_total_score_moves_ability_but_never_proves(pg, bank):
    eng = Engine(pg)
    at = T0
    for i in range(10):
        (s,) = eng.on_event(AggregateEvent(f"agg{i}", "s", at, 0.95, {bank["skill"]: 1.0}, paper_weight=5.0))
        assert s.status == "practising" and s.memory is None and s.passed_items == ()
        at += timedelta(days=1)
    assert eng.read("s", bank["skill"], at).mastery > 0.8


def test_prerequisites_seed_a_new_skill(pg, bank):
    """A tested prerequisite pulls the new skill's starting guess one way: strong basics pull up gently."""
    eng = Engine(pg)
    at = T0
    for q in bank["prereq_open"][:4]:
        eng.on_event(ans("s", q, True, at))
        at += timedelta(hours=1)
    pre = eng.read("s", bank["prereq"], at)
    v = eng.read("s", bank["skill_with_prereq"], at)
    fresh = eng.read("nobody", bank["skill_with_prereq"], at)
    assert f"prereq:{bank['prereq']}" in v.prior_source
    assert pre.theta - pre.state.b_ref > 0 and v.theta > fresh.theta and v.var < fresh.var


def test_events_are_idempotent_and_must_arrive_in_order(pg, bank):
    eng = Engine(pg)
    e = ans("s", bank["open"][0], True, T0 + timedelta(days=1))
    assert eng.on_event(e) and eng.on_event(e) == []
    assert pg.execute("SELECT count(*) FROM p2_answer_log").fetchone()[0] == 1
    with pytest.raises(ValueError, match="time order"):
        eng.on_event(ans("s", bank["open"][1], True, T0))


def test_naive_times_are_refused(pg, bank):
    with pytest.raises(ValueError, match="timezone"):
        Engine(pg).on_event(ans("s", bank["open"][0], True, datetime(2026, 7, 1)))


def test_replay_from_the_log_rebuilds_every_state(pg, bank):
    eng = Engine(pg)
    eng.set_grades("s", [CourseGrade(bank["course"], 0.7, T0 - timedelta(days=90))])
    at = T0
    plan = [(q, (i % 3) != 1, i % 4) for i, q in enumerate(bank["open"] + bank["mcq"])]
    for i, (q, ok, hints) in enumerate(plan):
        eng.on_event(ans("s", q, ok, at, hints=hints, time_spent_s=60.0 * (1 + i % 3), expected_time_s=90.0))
        at += timedelta(hours=7 * (i % 5) + 1)
    eng.on_event(AggregateEvent("agg", "s", at, 0.6, {bank["skill"]: 1.0}, paper_weight=3.0))
    eng.on_event(ans("s", bank["multi_tag_question"], True, at + timedelta(days=3)))
    stored = store.load_states(pg, "s")
    rebuilt = replay(pg, "s")
    assert rebuilt.keys() == stored.keys()
    for k, s in stored.items():
        assert rebuilt[k] == s, k


def test_log_holds_every_field_t028_needs(pg, bank):
    eng = Engine(pg)
    eng.on_event(ans("s", bank["open"][0], True, T0, hints=1, time_spent_s=40.0, expected_time_s=60.0))
    row = pg.execute("""SELECT event_id, question_id, skill_id, at, y, weight, a, b, c, p_before, theta_before,
                               var_before, recall_before, theta_after, var_after, fsrs_review, fsrs_grade, fsrs_s_after,
                               status_before, status_after, config_version, fsrs_version, fsrs_scale, event, due_after
                        FROM p2_answer_log""").fetchone()
    assert row[23]["hints"] == 1 and row[15:18] == (False, None, None)
    assert row[5] > 0 and row[24] is not None  # ability evidence and a short follow-up


def test_reading_an_unseen_skill_shows_its_prior_and_writes_nothing(pg, bank):
    eng = Engine(pg)
    v = eng.read("nobody", bank["skill"], datetime(2026, 7, 1, tzinfo=UTC))
    assert v.status == "new" and v.prior_source == "none" and v.var == eng.cfg.var_max
    assert pg.execute("SELECT count(*) FROM p2_topic_state").fetchone()[0] == 0
