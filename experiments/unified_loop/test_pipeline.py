from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from experiments.prototype_2.benchmark_sim.arms import LabGraph
from experiments.prototype_2.evidence import AnswerEvent, Hint
from experiments.unified_loop.pipeline import Offer, UnifiedLoop
from experiments.unified_loop.simulate import load_integration

START = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def integration():
    return load_integration()


def setup_loop(integration, *, review="fsrs", difficulty=None):
    skills = [
        {"skill_id": "base", "course_id": "course", "prerequisites": [], "l2_id": "foundation"},
        {"skill_id": "next", "course_id": "course", "prerequisites": ["base"], "l2_id": "new"},
    ]
    items = [
        {"id": f"{s}-{i:02}", "skill_id": s, "course_id": "course", "difficulty": difficulty or 2 + i % 7,
         "format": "mcq" if i % 2 else "numeric", "options": [1, 2, 3, 4] if i % 2 else None}
        for s in ("base", "next") for i in range(20)
    ]
    items.append({"id": "unsafe", "skill_id": "base", "course_id": "course", "difficulty": 5,
                  "format": "mcq", "options": [1, 2]})
    graph = LabGraph(skills, items)
    loop = UnifiedLoop(graph, {q: 30.0 for q in graph.items}, set(graph.items) - {"unsafe"},
                       integration, "student", START, review=review)
    return loop


def answer(uid, offer, at, *, correct=True, attempt=1, hints=(), session="session", reveal=None):
    return AnswerEvent(uid, "student", offer.question_id, correct, at, attempt=attempt, time_spent_s=30,
                       session_id=session, hint_events=hints, revealed_at=reveal)


def test_entry_prerequisite_bank_budget_and_notebook(integration):
    loop = setup_loop(integration)
    assert loop.recommend(START, 60) is None
    loop.enter([{"course_id": "course", "self_report": "advanced", "topic_self_reports": {"foundation": "beginner"}}],
               completed_skills=["base"])
    assert not loop.proven("base")
    assert loop.recommend(START, 29) is None
    offer = loop.recommend(START, 60)
    assert (offer.skill_id, offer.intent) == ("base", "prerequisite_check")
    assert loop.recommend(START, 60) == offer
    loop.notebook.add(offer.question_id)
    alternative = loop.recommend(START, 60)
    assert alternative.question_id not in {"unsafe", offer.question_id}
    excluded = set(loop.graph.by_skill["base"])
    assert loop.recommend(START, 60, excluded=excluded) is None


def test_assisted_events_are_weighted_and_replay_is_idempotent(integration):
    loop = setup_loop(integration)
    loop.enter([{"course_id": "course"}])
    offer = loop.recommend(START, 90)
    at = START + timedelta(seconds=30)
    hint = Hint(START + timedelta(seconds=4), "step")
    events = (answer("first", offer, at, correct=False, hints=(hint,)),
              answer("retry", offer, at + timedelta(seconds=30), attempt=2, hints=(hint,)))
    closed = events[-1].at
    row = loop.record("offer", offer, closed, events)
    assert 0 < row.weights[1] < row.weights[0] < 1
    assert not row.proof_updated and not loop.proven("base")
    assert loop.due_at("base") == closed + timedelta(hours=24)
    assert loop.record("offer", offer, closed, events) == row
    assert len(loop.ledger) == 1
    with pytest.raises(ValueError, match="already recorded"):
        loop.record("offer", offer, closed, events[:1])
    with pytest.raises(ValueError, match="duplicate answer"):
        loop.record("different-offer", replace(offer, at=closed), closed, events)
    assert len(loop.ledger) == 1


def test_review_uses_ladder_until_two_independent_days(integration):
    loop = setup_loop(integration)
    loop.enter([{"course_id": "course"}], completed_skills=["base"])
    at = START
    for i in range(40):
        offer = loop.recommend(at, 60)
        at += timedelta(minutes=1)
        loop.record(f"offer-{i}", offer, at, (answer(f"e-{i}", offer, at),))
        if loop.proven("base"):
            break
    assert loop.proven("base")
    before = loop.due_at("base")
    assert before == at + timedelta(days=1)
    offer = loop.recommend(before, 60, reviewed={"next"})
    assert offer.intent == "review"
    at = before + timedelta(seconds=30)
    record = loop.record("due", offer, at, (answer("due-answer", offer, at, session="second-day"),))
    assert record.scheduler == "fsrs" and loop.due_at("base") > at
    before = loop.due_at("base")
    offer = loop.recommend(before, 60, reviewed={"next"})
    at = before + timedelta(seconds=30)
    row = loop.record("assisted", offer, at,
                      (answer("assisted-answer", offer, at, hints=(Hint(before),), session="third-day"),))
    assert row.scheduler == "fsrs" and not row.proof_updated
    assert loop.scheduled["base"].at == before and loop.proven("base")
    assert loop.due_at("base") == at + timedelta(hours=24)
    offer = loop.recommend(loop.due_at("base"), 60, reviewed={"next"})
    at = offer.at + timedelta(seconds=30)
    loop.record("failed", offer, at, (answer("review-miss", offer, at, correct=False, session="fourth-day"),))
    assert not loop.proven("base") and "base" not in loop.scheduled


def test_student_report_orders_diagnostic_without_creating_proof(integration):
    beginner, advanced = [setup_loop(integration) for _ in range(2)]
    beginner.enter([{"course_id": "course", "self_report": "beginner"}])
    advanced.enter([{"course_id": "course", "self_report": "advanced"}])
    first, second = [loop.recommend(START, 60) for loop in (beginner, advanced)]
    assert first.skill_id == second.skill_id and first.intent == second.intent == "diagnose"
    first_difficulty = beginner.graph.items[first.question_id]["difficulty"]
    assert first_difficulty < advanced.graph.items[second.question_id]["difficulty"]
    assert not beginner.proven(first.skill_id) and not advanced.proven(second.skill_id)
    assert beginner.states == advanced.states == {}


def test_help_timestamps_distinguish_a_clean_first_answer_from_a_reveal(integration):
    loop = setup_loop(integration)
    loop.enter([{"course_id": "course"}])
    offer = loop.recommend(START, 120)
    first_at, second_at = START + timedelta(seconds=30), START + timedelta(seconds=60)
    hint = Hint(first_at + timedelta(seconds=5))
    reveal = first_at + timedelta(seconds=15)
    row = loop.record(
        "then-reveal", offer, second_at,
        (answer("clean-miss", offer, first_at, correct=False), answer("revealed-retry", offer, second_at, attempt=2)),
        hints=(hint,), revealed_at=reveal,
    )
    assert row.proof_updated and row.weights == (1, 0)
    assert row.hints == (hint,) and row.revealed_at == reveal
    assert loop.proof_states[offer.skill_id].assessments_taken == 1
    assert not loop.proven(offer.skill_id)


def test_unproven_skill_stops_after_its_fresh_bank_is_used(integration):
    loop = setup_loop(integration)
    loop.enter([{"course_id": "course"}])
    at = START
    questions = set()
    for i in range(20):
        offer = loop.recommend(at, 60, reviewed={"next"})
        assert offer.question_id not in questions
        questions.add(offer.question_id)
        at += timedelta(seconds=30)
        loop.record(f"miss-{i}", offer, at, (answer(f"e-{i}", offer, at, correct=False),))
    assert loop.recommend(at, 60, reviewed={"next"}) is None
    assert loop.recommend(at, 60).skill_id == "next"
    assert loop.needs_fresh_practice() == {"base"}
    assert not loop.proven("base")


def test_clean_independent_answers_can_prove_a_skill_inside_an_18_item_bank(integration):
    loop = setup_loop(integration)
    loop.enter([{"course_id": "course"}])
    excluded = {"base-18", "base-19"}
    at = START
    used = set()
    for i in range(18):
        offer = loop.recommend(at, 60, excluded=excluded, reviewed={"next"})
        assert offer.question_id not in used
        used.add(offer.question_id)
        at += timedelta(seconds=30)
        loop.record(f"pass-{i}", offer, at, (answer(f"e-{i}", offer, at),))
        if loop.proven("base"):
            break
    assert loop.proven("base")
    review = loop.recommend(loop.due_at("base"), 60, excluded=excluded, reviewed={"next"})
    assert review.intent == "review" and review.question_id not in used


def test_fast_proof_awards_earlier_from_fresh_strong_answers(integration, monkeypatch):
    old = setup_loop(integration, difficulty=7)

    def prove(loop):
        loop.enter([{"course_id": "course"}])
        at = START
        for i in range(len(loop.graph.by_skill["base"])):
            offer = loop.recommend(at, 60, reviewed={"next"})
            at += timedelta(seconds=30)
            loop.record(f"pass-{i}", offer, at, (answer(f"e-{i}", offer, at),))
            if loop.proven("base"):
                assert loop.due_at("base") == at + timedelta(days=1)
                return i + 1
        pytest.fail("perfect unaided answers did not earn Proven")

    old_count = prove(old)
    monkeypatch.setattr(integration.settings, "ACTIVE", integration.settings.PRESETS["d019"].copy())
    faster = setup_loop(integration, difficulty=7)
    assert prove(faster) < old_count


def test_fast_proof_excludes_help_repeats_and_easy_only_answers(integration, monkeypatch):
    monkeypatch.setattr(integration.settings, "ACTIVE", integration.settings.PRESETS["d019"].copy())
    loop = setup_loop(integration, difficulty=4)
    loop.enter([{"course_id": "course"}])
    end = START + timedelta(seconds=30)
    offer = Offer("base", "base-00", "practice", START, 30, 0.8)
    hint = Hint(START)
    row = loop.record("hinted", offer, end, (answer("first", offer, end, hints=(hint,)),))
    assert 0 < row.weights[0] < 1 and not row.proof_updated
    offered_again = replace(offer, at=end)
    end += timedelta(seconds=30)
    row = loop.record("repeat", offered_again, end, (answer("second", offered_again, end),))
    assert row.weights == (1,) and not row.proof_updated
    assert loop.proof_states["base"].proof_checks == 0
    for i in range(1, 20):
        offer = replace(offer, at=end, question_id=f"base-{i:02}")
        end += timedelta(seconds=30)
        row = loop.record(f"fresh-{i}", offer, end, (answer(f"answer-{i}", offer, end),))
        assert row.proof_updated and not row.proven
    assert loop.proof_states["base"].proof_checks == 19
    assert not loop.proof_states["base"].proof_passed_questions


def test_picker_and_prediction_share_calibrated_difficulty(integration):
    loop = setup_loop(integration)
    loop.enter([{"course_id": "course"}])
    qid = "base-00"
    loop.core.items.calibrated[qid] = -2.0
    excluded = set(loop.graph.by_skill["base"]) - {qid}
    offer = loop.recommend(START, 60, excluded=excluded)
    assert offer.question_id == qid
    assert loop.predict_prob(loop.graph.items[qid], START) == pytest.approx(offer.predicted_success)
    assert loop._item_parameters(qid).b == -2.0


def test_calibration_answer_is_logged_without_updating_learner_or_proof(integration):
    loop = setup_loop(integration)
    loop.enter([{"course_id": "course"}])
    offer = replace(loop.recommend(START, 60), intent="calibration")
    closed_at = START + timedelta(seconds=30)
    answers = [answer("provisional-answer", offer, closed_at)]
    row = loop.record("provisional", offer, closed_at, answers)

    assert row.answers == tuple(answers)
    assert row.weights == (0.0,)
    assert not row.proof_updated
    assert offer.skill_id not in loop.states
    assert offer.skill_id not in loop.proof_states
    assert loop.due_at(offer.skill_id) is None
    assert loop.memory_observations[offer.skill_id] == 0
    assert loop.seen[offer.question_id] == START
    assert loop.record("provisional", offer, closed_at, answers) is row
    assert loop.presentations[offer.skill_id] == 1


def test_calibration_fit_uses_observed_outcomes_and_neutral_start():
    from experiments.prototype_2.config import Config
    from experiments.prototype_2.item_params import ItemParams
    from experiments.unified_loop.calibration import fit_skill

    params = {q: ItemParams(q, 1.0, authored, 0.0, "numeric") for q, authored in (
        ("easy", 3.0), ("hard", -3.0), ("field", -3.0),
    )}
    rows = [
        ((("easy", i % 5 != 0), ("hard", i % 5 == 0)), (("field", i % 5 == 0),))
        for i in range(40)
    ]
    pilot, field, promoted, _ = fit_skill(rows, rows[:10], params, Config())

    assert pilot["easy"].difficulty < 0 < pilot["hard"].difficulty
    assert pilot["easy"].difficulty == pytest.approx(-pilot["hard"].difficulty)
    assert field["field"].difficulty > 0
    assert promoted["field"] == field["field"]
    _, _, without_validation, _ = fit_skill(rows, [], params, Config())
    assert not without_validation
