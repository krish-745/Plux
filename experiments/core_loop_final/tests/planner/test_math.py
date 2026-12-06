"""The pure pieces: the 3PL update, evidence weights, priors and FSRS-6 step by step (no graph needed, but the suite
still runs only with Postgres up: conftest)."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from experiments.core_loop_final.fsrs.fsrs import DEFAULT_WEIGHTS, FsrsScheduler
from experiments.core_loop_final.fsrs.review import Review
from experiments.core_loop_final.planner import belief, evidence, memory, prior
from experiments.core_loop_final.planner.config import Config
from experiments.core_loop_final.planner.diagnostic import Diagnostic
from experiments.core_loop_final.planner.item_params import ItemParams, b_ref, guess_floor, item_params, to_b

CFG = Config()
T0 = datetime(2026, 7, 1, 9, tzinfo=UTC)


def test_difficulty_maps_to_about_plus_minus_three():
    assert to_b(1, CFG) == pytest.approx(-3.0)
    assert to_b(10, CFG) == pytest.approx(3.0)
    assert to_b(None, CFG) == 0.0


def test_guess_floor_by_format():
    assert guess_floor("mcq", 4, CFG) == 0.25
    assert guess_floor("mcq", 5, CFG) == 0.2
    assert guess_floor("mcq", None, CFG) == CFG.c_mcq_default
    assert guess_floor("msq", None, CFG) == CFG.c_msq
    assert guess_floor("numeric", None, CFG) == CFG.c_open


def test_shared_item_parameters_apply_to_scoring_and_question_selection():
    cfg = Config.from_json(Config(a_by_format={"mcq": 1.6}, guess_odds_by_format={"mcq": 0.5}).to_json())
    mcq = item_params("choice", 5.5, "mcq", 4, cfg)
    assert mcq.a == 1.6 and mcq.c == pytest.approx(1 / 7)
    assert guess_floor("mcq", 5, cfg) == pytest.approx(1 / 9)
    assert item_params("num", 5.5, "numeric", None, cfg) == item_params("num", 5.5, "numeric", None, CFG)

    questions = {"choice": (5.5, "mcq", 4), "num": (5.5, "numeric", None)}
    kg = SimpleNamespace(question=questions.__getitem__)
    core = SimpleNamespace(items=SimpleNamespace(b=lambda q: 0.0))
    candidates = [(q, metadata[1]) for q, metadata in questions.items()]
    assert Diagnostic(SimpleNamespace(cfg=CFG, kg=kg, core=core))._best_question("s", 0.0, candidates)[0] == "num"
    assert Diagnostic(SimpleNamespace(cfg=cfg, kg=kg, core=core))._best_question("s", 0.0, candidates)[0] == "choice"
    with pytest.raises(ValueError):
        Config(a_by_format={"mcq": float("nan")})


def test_b_ref_falls_back_to_course_then_zero():
    assert b_ref([1.0, 2.0, 3.0], [9.0]) == 2.0
    assert b_ref([], [-1.0, 1.0]) == 0.0
    assert b_ref([], [2.0]) == 2.0
    assert b_ref([], []) == 0.0


def test_one_newton_step_is_the_textbook_update():
    cfg = Config(newton_steps=1, process_noise=0.0)
    u = belief.update(0.3, 0.8, 1.0, 1.0, 1.0, 0.5, 0.0, cfg)
    p = belief.sigmoid(0.3 - 0.5)
    var = 1 / (1 / 0.8 + p * (1 - p))
    assert u.theta == pytest.approx(0.3 + var * (1 - p))
    p_new = belief.sigmoid(u.theta - 0.5)  # the final uncertainty is read at the new ability (Laplace at the mode)
    assert u.var == pytest.approx(1 / (1 / 0.8 + p_new * (1 - p_new)))


def test_right_moves_up_wrong_moves_down_and_var_shrinks():
    up = belief.update(0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, CFG)
    down = belief.update(0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, CFG)
    assert up.theta > 0 > down.theta
    assert up.var < 1.0 + CFG.process_noise


def test_a_hint_moves_less_even_for_a_strong_student():
    # the failure of lowering a instead of the weight: from theta = 3 a hinted right answer moved more than a clean one
    clean = belief.update(3.0, 0.3, 1.0, 1.0, 1.0, 0.0, 0.0, CFG)
    hinted = belief.update(3.0, 0.3, 1.0, CFG.hint_factor ** 2, 1.0, 0.0, 0.0, CFG)
    assert 0 < hinted.theta - 3.0 < clean.theta - 3.0


def test_a_lucky_guess_moves_a_weak_student_less_on_an_mcq():
    open_q = belief.update(-2.0, 1.5, 1.0, 1.0, 1.0, 0.0, 0.02, CFG)
    mcq = belief.update(-2.0, 1.5, 1.0, 1.0, 1.0, 0.0, 0.25, CFG)
    assert mcq.theta - (-2.0) < 0.5 * (open_q.theta - (-2.0))


def test_zero_weight_changes_nothing_but_the_noise():
    u = belief.update(0.4, 0.5, 1.0, 0.0, 1.0, 0.0, 0.0, CFG)
    assert u.theta == 0.4 and u.var == pytest.approx(0.5 + CFG.process_noise)


def test_var_never_exceeds_the_cap():
    assert belief.update(0.0, 5.0, 1.0, 0.0, 1.0, 0.0, 0.0, CFG).var == CFG.var_max


def _answer(**kw):
    base = dict(event_id="e", student_id="s", question_id="q", correct=True, at=T0)
    return evidence.AnswerEvent(**{**base, **kw})


ITEM = ItemParams("q", 1.0, 0.0, 0.02, "numeric")


def test_evidence_weights():
    assert evidence.answer_weight(_answer(), CFG) == (1.0, "")
    assert evidence.answer_weight(_answer(hints=2), CFG)[0] == pytest.approx(0.49)
    assert evidence.answer_weight(_answer(attempt=2), CFG) == (0.25, "retry")
    legacy = Config.from_json({})
    assert evidence.answer_weight(_answer(attempt=2), legacy) == (0.0, "retry")
    rapid = _answer(correct=False, time_spent_s=5, expected_time_s=100)
    assert evidence.answer_weight(rapid, CFG) == (0.0, "rapid guess")
    assert evidence.answer_weight(_answer(correct=True, time_spent_s=5, expected_time_s=100), CFG)[0] == 1.0
    slow = evidence.answer_weight(_answer(time_spent_s=500, expected_time_s=100), CFG)[0]
    assert CFG.time_factor_floor <= slow < 1.0


def test_tag_weights_split_one_answer_across_skills():
    obs = evidence.from_answer(_answer(), ITEM, {"x": 0.7, "y": 0.3}, CFG)
    assert [(o.skill_id, o.w) for o in obs] == [("x", 0.7), ("y", 0.3)]
    assert all(o.memory_event and o.passed for o in obs)


def test_a_retry_is_logged_but_never_a_pass_or_a_review():
    (o,) = evidence.from_answer(_answer(attempt=3), ITEM, {"x": 1.0}, CFG)
    assert o.w == 0.125 and o.assisted_success and not o.passed and not o.memory_event


def test_choice_retry_and_timed_hint_weights():
    nudge = evidence.Hint(T0, "nudge")
    later_step = evidence.Hint(T0 + timedelta(seconds=1), "step")
    first = _answer(hint_events=(nudge, later_step))
    (assisted,) = evidence.from_answer(first, ITEM, {"x": 1.0}, CFG)
    assert assisted.w == pytest.approx(0.7)
    assert assisted.assisted_success and not assisted.passed and not assisted.memory_event
    retry = _answer(attempt=2, hint_events=(nudge, later_step), at=T0 + timedelta(seconds=2))
    assert evidence.answer_weight(retry, CFG, "numeric")[0] == pytest.approx(0.25 * 0.7 * 0.4)
    assert evidence.answer_weight(retry, CFG, "mcq")[0] == pytest.approx(0.125 * 0.7 * 0.4)
    revealed = _answer(revealed_at=T0)
    (practice_only,) = evidence.from_answer(revealed, ITEM, {"x": 1.0}, CFG)
    assert practice_only.w == 0 and practice_only.assisted_success and not practice_only.memory_event


def test_aggregate_is_one_weighted_observation_per_skill():
    e = evidence.AggregateEvent("e", "s", T0, 0.6, {"x": 0.5, "y": 0.5}, paper_weight=4.0, difficulty=7)
    obs = evidence.from_aggregate(e, {"x": 0.0, "y": 0.0}, 0.02, CFG)
    assert [(o.skill_id, o.y, o.w) for o in obs] == [("x", 0.6, 2.0), ("y", 0.6, 2.0)]
    assert all(o.b == pytest.approx(1.0) and not o.memory_event and not o.passed for o in obs)


def test_event_json_round_trip():
    a = _answer(hints=1, time_spent_s=30.0, expected_time_s=60.0, session_id="session-a",
                hint_events=(evidence.Hint(T0),), revealed_at=T0)
    assert evidence.event_from_json(a.to_json()) == a
    g = evidence.AggregateEvent("e", "s", T0, 0.5, {"x": 1.0}, 2.0, None)
    assert evidence.event_from_json(g.to_json()) == g


def test_legacy_prior_order_and_aging():
    """The old if-else, kept as the evaluation's baseline arm (prior_mode = "legacy")."""
    cfg = Config(var_max=1.5)
    fresh = prior.CourseGrade("C", 0.9, T0)
    old = prior.CourseGrade("C", 0.9, T0 - timedelta(days=400))
    p_fresh = prior.legacy_initial(0.5, [fresh], [], T0, cfg)
    assert p_fresh.theta == pytest.approx(belief.logit(0.825) + 0.5) and p_fresh.var == cfg.var_grade
    assert prior.legacy_initial(0.5, [old], [], T0, cfg).var == pytest.approx(min(cfg.var_max, 0.55 + 0.8))
    assert prior.legacy_initial(0.5, [prior.CourseGrade("C", 0.4, T0), fresh], [], T0, cfg).source == "grade:C"
    assert prior.legacy_initial(0.5, [], [1.0, 2.0], T0, cfg) == prior.Prior(1.5, cfg.var_prereq, "prereqs")
    assert prior.legacy_initial(0.5, [], [], T0, cfg) == prior.Prior(0.5, cfg.var_max, "none")


def test_fsrs_step_by_step_matches_engine_replay():
    """memory.Fsrs applied one review at a time gives what engine/fsrs.py gives replaying the whole history."""
    rnd = random.Random(7)
    f = memory.Fsrs(DEFAULT_WEIGHTS)
    for _ in range(30):
        at, hist, m = T0, [], None
        for i in range(rnd.randint(1, 12)):
            at += timedelta(days=rnd.choice([0, 1, 2, 5, 11, 30]), hours=rnd.randint(0, 5))
            g = rnd.choice([1, 2, 3, 3, 4])
            hist.append(Review(at, g > 1, "answer", g, str(i)))
            if memory.is_review(m, at):
                m = f.start(g, at) if m is None else f.review(m, g, at)
        s, d, last, _ = FsrsScheduler(DEFAULT_WEIGHTS).replay(hist)
        assert (m.s, m.d, m.last_review_at) == (pytest.approx(s), pytest.approx(d), last)
        assert f.due_at(m, 0.9) == FsrsScheduler(DEFAULT_WEIGHTS, retention=0.9).due(hist)


def test_fsrs_grades():
    assert memory.grade(False, False, False, 0, 0) == memory.AGAIN
    assert memory.grade(True, True, True, 9, 0) == memory.HARD
    assert memory.grade(True, False, True, 1.0, 0.0) == memory.EASY
    assert memory.grade(True, False, True, -1.0, 0.0) == memory.GOOD
    assert memory.grade(True, False, False, 1.0, 0.0) == memory.GOOD


def test_forgetting_widens_var_and_is_capped():
    f = memory.Fsrs(DEFAULT_WEIGHTS)
    m = f.start(memory.GOOD, T0)
    r_week, r_year = f.recall_at(m, T0 + timedelta(days=7)), f.recall_at(m, T0 + timedelta(days=365))
    assert 1.0 > r_week > r_year > 0
    assert memory.var_eff(0.2, r_week, CFG) < memory.var_eff(0.2, r_year, CFG) <= CFG.var_max
    assert f.recall_at(None, T0) == 1.0
