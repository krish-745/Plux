"""The D017 switches, the batched re-plan, the number check, and the 'assumed, not measured' list."""

import importlib

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.narrate import check
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration, SkillKTState


@pytest.fixture(autouse=True)
def _restore():
    yield
    settings.use("baseline")


def _answer(s, y, item, day, calib=Calibration()):
    return kt.update_skill(s, y, 1.2, item, day, calib)


def _fresh():
    return kt.init_skill("t", Calibration())


def test_default_is_baseline():
    assert settings.ACTIVE["proof_rule"] == "baseline" and settings.ACTIVE["review_ladder"] is None


def test_every_assumed_number_matches_the_code():
    for label, mod, path, value, _ in settings.ASSUMED:
        obj = importlib.import_module(f"experiments.prototype_1_3.{mod}")
        for part in path.split("."):
            obj = getattr(obj, part)
            if isinstance(obj, type):
                obj = obj(name="x")
        assert obj == value, label


def test_bar_elo_needs_more_than_three_passes_and_two_items():
    settings.use("d017")
    s = _fresh()
    for i in range(3):
        s = _answer(s, 1.0, f"q{i}", i)
    assert s.assessments_taken == 3 and len(s.passed_items) == 3
    proven_at = None
    for i in range(3, 30):
        if s.proficiency_demonstrated:
            proven_at = i
            break
        s = _answer(s, 1.0, f"q{i}", i)
    assert proven_at is not None and proven_at > 3  # the Elo bar costs extra answers
    one_item = _fresh()
    for i in range(20):
        one_item = _answer(one_item, 1.0, "same", i)
    assert len(one_item.passed_items) == 1 and not one_item.proficiency_demonstrated


def test_d019_uses_fast_k_and_requires_distinct_strong_questions():
    settings.use("d019")

    def answer(state, qid, *, wrapper=None, eligible=True, strong=True, unseen=True):
        proof = AssessmentProof(question_id=qid, trust="machine-checked", eligible=eligible,
                                strong=strong, unseen=unseen)
        return kt.update_skill(state, 1.0, 1.2, wrapper or qid, state.assessments_taken + 1,
                               Calibration(), proof=proof)

    state = answer(_fresh(), "one")
    assert state.elo_theta == pytest.approx(0.5)
    for _ in range(20):
        state = answer(state, "one", wrapper="ex_one", strong=False, unseen=False)
        state = answer(state, "proposed", eligible=False, strong=False)
    assert state.elo_theta > 2 and state.proof_checks == 21
    assert state.passed_items == ["one"] and not state.proficiency_demonstrated
    state = answer(state, "two")
    assert state.proof_passed_questions == ["one", "two"] and state.proficiency_demonstrated
    due = state.next_review_day
    state = answer(state, "repeated", eligible=False, strong=False)
    assert state.proficiency_demonstrated and state.next_review_day == due


def test_wheel_spin_is_quiet_for_two_misses_and_fires_after_ten_tries():
    from experiments.prototype_1_3.triggers import struggling

    s = _fresh()
    s = _answer(_answer(s, 0.0, "a", 0), 0.0, "b", 1)
    assert struggling(s, 0.0)  # the baseline 2-in-a-row rule
    settings.use("d017")
    assert not struggling(s, 0.0)
    for i in range(2, 10):
        s = _answer(s, 0.0, f"q{i}", i)
    assert struggling(s, 0.0)
    s2 = _fresh()
    for i, y in enumerate([0.0, 1.0, 1.0, 1.0] + [0.0] * 8):
        s2 = _answer(s2, y, f"q{i}", i)
    assert s2.ever_run and not struggling(s2, 0.0)  # once three in a row happened, it is not wheel-spin


def test_review_ladder_climbs_on_passes_and_restarts_on_a_miss():
    settings.use("d017")
    s = _fresh()
    for i in range(40):
        s = _answer(s, 1.0, f"q{i}", float(i) * 0.01)
        if s.proficiency_demonstrated:
            break
    assert s.proficiency_demonstrated and s.next_review_day is not None
    day = s.next_review_day
    s = _answer(s, 1.0, "r1", day)
    assert s.review_k == 1 and s.next_review_day == pytest.approx(day + 3)
    s = _answer(s, 0.0, "r2", s.next_review_day)
    # one miss sets consecutive_misses to 1, which un-proves at once (stricter than T020's two failed reviews)
    assert not s.proficiency_demonstrated and s.review_k == 0 and s.next_review_day is None


def test_narration_check_catches_real_course_codes_and_numbers():
    facts = {"a": "CSX06", "est": 0.8123, "n": 17}
    assert check("Take CSX06; your estimate is 0.81 (81%).", facts) == []
    assert check("Take CSX99.", facts) == ["CSX99"]
    assert check("Your estimate is 0.95.", facts) == ["number 0.95"]
    assert check("Open a_star_search now.", facts) == ["a_star_search"]
    assert check("Over 17 answers, in 2 weeks.", facts) == []


def test_a_due_review_is_in_the_week_and_the_plan_verifies():
    import pytest as _p

    from experiments.prototype_1_3 import real_run as RR
    from experiments.prototype_1_3.event_store import Store
    from experiments.prototype_1_3.orchestrator import Buddy
    from experiments.prototype_1_3.rules import REAL_RULES
    from experiments.prototype_1_3.verify import verify_plan

    try:
        kg, c2l = RR.make_world()
        p, _ = RR.R.read_student("S028")
    except Exception:
        _p.skip("graph or students not pulled")
    prof = RR.R.profile_dict(p, kg, c2l)
    settings.use("d017")
    st = Store(kg, Calibration())
    buddy = Buddy(st, rules=dict(REAL_RULES))
    st.reset_all([prof])
    sid = prof["student_id"]
    buddy.initial_plan(sid)
    topic = next(k for k in kg.micro if len(kg.resources_for(k)) > 1 and kg.goals[st.profile(sid).goal_id].targets.get(k))
    states = st.states(sid)
    s = states[topic]
    s.proficiency_demonstrated, s.next_review_day = True, 1.0  # a proven topic whose review day has come
    st._write_states(sid, {**states, topic: s})
    st.now_days = 5.0
    plan = buddy._compose(sid, buddy._macro(sid), {}, {})
    assert topic in plan["week"].get("reviews_due", [])
    assert verify_plan(plan, st.profile(sid), kg, st.planning_states(sid), buddy.rules) == []


def test_a_field_name_and_a_percent_are_not_invented_facts():
    facts = {"why": {"lcb_25": 0.8388}, "p": 0.99937}
    assert check("The LCB25 is 0.8388, and p is 99.94%.", facts) == []
    assert check("The LCB25 is 0.8388, and p is 99.94%.", {"x": 1}) != []
