"""I-502 #3 and #4 behind the i502 preset: a failed review is back to Practising; a review asks a fresh question.

d017 must not change (T022 runs on it), so each behaviour is checked against d017 too.
"""

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import micro, settings
from experiments.prototype_1_3.schemas import Calibration


@pytest.fixture(autouse=True)
def _restore():
    yield
    settings.use("baseline")


def _answer(s, y, item, day):
    return kt.update_skill(s, y, 1.2, item, day, Calibration())


def _proven(preset):
    settings.use(preset)
    s = kt.init_skill("t", Calibration())
    for i in range(60):
        s = _answer(s, 1.0, f"q{i}", i * 0.01)
        if s.proficiency_demonstrated:
            return s
    raise AssertionError("never proven")


def test_every_preset_has_the_same_switches():
    keys = {frozenset(p) for p in settings.PRESETS.values()}
    assert len(keys) == 1


def test_i502_keeps_d017_apart_from_the_three_i502_switches():
    d, i = settings.PRESETS["d017"], settings.PRESETS["i502"]
    assert {k for k in d if d[k] != i[k]} == {"review_fail", "review_pick", "struggle_rule"}


@pytest.mark.parametrize("y", [0.0, 0.5, 0.69])
def test_i502_a_failed_review_is_back_to_practising_and_one_pass_does_not_reprove(y):
    s = _proven("i502")
    due = s.next_review_day
    s = _answer(s, y, "qR", due)
    assert not s.proficiency_demonstrated
    assert s.elo_theta == 0.0 and s.passed_items == [] and s.review_k == 0 and s.next_review_day is None
    s = _answer(s, 1.0, "q0", due + 1)
    assert not s.proficiency_demonstrated  # the full rule again: two passes and Elo back over the bar


def test_d017_unchanged_a_near_pass_review_unproves_and_one_old_pass_reproves():
    # what the probe found on 15 Nov: under d017 the gates re-run on a review, and the kept passes make re-proof cheap
    s = _proven("d017")
    due = s.next_review_day
    s = _answer(s, 0.69, "qR", due)
    assert not s.proficiency_demonstrated
    s = _answer(s, 1.0, "q0", due + 1)
    assert s.proficiency_demonstrated


def test_i502_a_passed_review_climbs_the_ladder_even_when_elo_dips():
    s = _proven("i502")
    due = s.next_review_day
    s = _answer(s, 0.75, "qR", due)  # a pass, but under the Elo expectation at the bar
    assert s.proficiency_demonstrated and s.review_k == 1
    assert s.next_review_day == pytest.approx(due + settings.ACTIVE["review_ladder"][1])


def test_i502_an_answer_before_the_review_is_due_changes_nothing_on_the_ladder():
    s = _proven("i502")
    due = s.next_review_day
    s2 = _answer(s, 0.0, "qX", due - 0.5)
    assert s2.proficiency_demonstrated and s2.review_k == s.review_k and s2.next_review_day == due


class _R:
    def __init__(self, i):
        self.id, self.activity, self.passive, self.format = f"q{i}", "quiz_item", False, "mcq"
        self.minutes, self.time_basis = 2, "marks"


class _KG:
    def __init__(self, n):
        self.res = [_R(i) for i in range(n)]

    def resources_for(self, _):
        return self.res


def _state(passed, taken):
    s = kt.init_skill("t", Calibration())
    s.passed_items, s.assessments_taken = passed, taken
    return s


def test_a_fresh_review_skips_questions_already_passed():
    s = _state(["q0", "q1"], taken=6)  # rotation would start at q0 (6 % 3)
    assert [i["id"] for i in micro.bridge("t", _KG(3), s)["items"]] == ["q0"]
    assert [i["id"] for i in micro.bridge("t", _KG(3), s, fresh=True)["items"]] == ["q2"]


def test_a_fresh_review_falls_back_to_a_passed_question_when_none_is_new():
    s = _state(["q0", "q1"], taken=7)
    assert [i["id"] for i in micro.bridge("t", _KG(2), s, fresh=True)["items"]] == ["q1"]


def _unit(*states):
    return list(states)


def _with(attempts, ever_run=False):
    s = kt.init_skill("t", Calibration())
    s.assessments_taken, s.ever_run = attempts, ever_run
    return s


def test_course_wheel_spin_counts_a_courses_topics_together():
    from experiments.prototype_1_3 import triggers

    settings.use("i502")
    a, b = _with(6), _with(5)  # 6 + 5 = 11 attempts across the course, never three in a row
    assert triggers.struggling(a, 0.0, _unit(a, b))
    assert not triggers.struggling(a, 0.0)  # alone: 6 tries, not enough
    settings.use("d017")
    assert not triggers.struggling(a, 0.0, _unit(a, b))  # the per-topic rule ignores the unit


def test_course_wheel_spin_is_quiet_once_any_topic_of_the_course_had_a_run_of_three():
    from experiments.prototype_1_3 import triggers

    settings.use("i502")
    a, b = _with(6), _with(5, ever_run=True)
    assert not triggers.struggling(a, 0.0, _unit(a, b))
    c = _with(4)
    assert not triggers.struggling(c, 0.0, _unit(c, _with(5)))  # 9 attempts: under ten


def test_i502_a_failed_review_marks_the_topic_back_from_review_until_it_is_proven_again():
    s = _proven("i502")
    assert not s.back_from_review
    due = s.next_review_day
    s = _answer(s, 0.0, "qR", due)
    assert s.back_from_review and not s.proficiency_demonstrated
    t = due + 1
    for k in range(60):
        s = _answer(s, 1.0, f"qN{k}", t + k * 0.01)
        if s.proficiency_demonstrated:
            break
    assert s.proficiency_demonstrated and not s.back_from_review
