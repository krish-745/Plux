"""The lab's confident_elo proof rule (wbs/5.lab-flexible-proof). Simulated behaviour only; d017 stays live."""

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration, EvidenceEvent, SkillKTState


@pytest.fixture(autouse=True)
def _restore():
    settings.use("confident")
    yield
    settings.use("baseline")


def _answer(state, y, item, day, *, eligible=True):
    proof = AssessmentProof(question_id=item, trust="person-checked", eligible=eligible,
                            strong=eligible, unseen=item not in state.passed_items)
    return kt.update_skill(state, y, 1.2, item, day, Calibration(), proof=proof)


def _feed(results, items=None, *, eligible=True):
    s = kt.init_skill("t", Calibration())
    for k, y in enumerate(results):
        it = (items or [f"q{i % 5}" for i in range(len(results))])[k]
        s = _answer(s, y, it, float(k + 1), eligible=eligible)
    return s


def test_default_and_d017_unchanged():
    settings.use("baseline")
    assert settings.ACTIVE["proof_rule"] == "baseline"
    assert settings.PRESETS["d017"]["proof_rule"] == "bar_elo"


def test_uncertainty_shrinks_with_answers():
    a, b = _feed([1.0] * 3), _feed([1.0] * 10)
    assert b.elo_var < a.elo_var < settings.CONF_PRIOR_VAR


def test_steady_student_proves_before_an_erratic_one():
    steady = [1.0] * 30
    erratic = [1.0, 0.0, 1.0] * 10
    first = lambda rs: next((k for k in range(1, 31) if _feed(rs[:k]).proficiency_demonstrated), None)
    assert first(steady) is not None
    assert first(erratic) is None or first(erratic) > first(steady)


def test_two_lucky_answers_never_prove():
    assert not _feed([1.0, 1.0]).proficiency_demonstrated


def test_one_question_repeated_never_proves():
    assert not _feed([1.0] * 20, items=["q0"] * 20).proficiency_demonstrated


def test_latest_miss_blocks_proof():
    s = _feed([1.0] * 25 + [0.0])
    assert not s.proficiency_demonstrated


@pytest.mark.parametrize("score", [0.60, 0.852, 1.0])
def test_ineligible_answers_update_mastery_without_changing_proof(score):
    before = _feed([1.0, 1.0])
    after = _answer(before, score, "practice", 3.0, eligible=False)
    assert after.passed_items == before.passed_items
    assert (after.elo_theta, after.elo_var) == (before.elo_theta, before.elo_var)
    assert kt.proof_line(after) == kt.proof_line(before)
    assert after.predicted_mean != before.predicted_mean
    assert after.p_mastery != before.p_mastery


@pytest.mark.parametrize("proof_kind", ["ineligible", "hinted", "missing"])
def test_practice_miss_matches_an_eligible_miss_and_blocks_proof(proof_kind):
    before = _feed([1.0] * 25)
    assert before.proficiency_demonstrated
    eligible_miss = _answer(before, 0.0, "miss", 26.0)
    proof = None
    if proof_kind != "missing":
        proof = AssessmentProof(
            question_id="miss", trust="person-checked", eligible=proof_kind == "hinted",
            strong=False, unseen=False, confident_eligible=False,
        )
    practice_miss = kt.update_skill(before, 0.0, 1.2, "miss", 26.0, Calibration(), proof=proof)
    assert kt.confident_low(practice_miss) < kt.confident_low(before)
    assert practice_miss.model_dump() == eligible_miss.model_dump()
    assert not practice_miss.proficiency_demonstrated
    assert practice_miss.passed_items == before.passed_items
    assert "latest answer" in kt.proof_line(practice_miss)["words"]
    hinted_right = _answer(practice_miss, 0.852, "hinted-right", 27.0, eligible=False)
    assert kt.proof_line(hinted_right) == kt.proof_line(practice_miss)


def test_low_reported_assessment_informs_planning_without_changing_confident_proof():
    before = _feed([1.0] * 25)
    report = EvidenceEvent(event_id=1, student_id="fixture", node_id="t", signal_type="diagnostic_quiz",
                           raw_score=0, time_spent_mins=5, timestamp_days=26, assessment_edit=1)
    after = Store._apply(before, report, Calibration())
    proof_fields = {
        "elo_theta", "elo_var", "passed_items", "proof_checks", "proof_passed_questions",
        "proof_latest_pass", "proof_timestamp_days", "proficiency_demonstrated", "next_review_day", "review_k",
    }
    assert after.p_mastery < before.p_mastery
    assert after.model_dump(include=proof_fields) == before.model_dump(include=proof_fields)


def test_missing_proof_metadata_is_not_evidence():
    before = kt.init_skill("t", Calibration())
    after = kt.update_skill(before, 1.0, 1.2, "no-proof", 1.0, Calibration())
    assert after.passed_items == []
    assert (after.elo_theta, after.elo_var) == (before.elo_theta, before.elo_var)


def test_hinted_rights_never_prove_but_clean_rights_need_the_same_count():
    before = kt.init_skill("t", Calibration())
    hinted = before
    for n in range(60):
        hinted = _answer(hinted, 0.852, f"hint-{n}", (n + 1) / 100, eligible=False)
        assert not hinted.proficiency_demonstrated
    assert kt.proof_line(hinted) == kt.proof_line(before)
    count = 11  # the pinned middle setting at d_i=0, with one clean answer per day
    assert kt.proof_line(before)["more"] == count
    assert not _feed([1.0] * (count - 1)).proficiency_demonstrated
    assert _feed([1.0] * count).proficiency_demonstrated


def test_eligible_miss_lowers_proof_and_hint_cannot_clear_the_miss():
    before = _feed([1.0] * 25)
    miss = _answer(before, 0.0, "miss", 26.0)
    assert kt.confident_low(miss) < kt.confident_low(before)
    assert not miss.proficiency_demonstrated
    hinted = _answer(miss, 0.852, "hint", 27.0, eligible=False)
    assert not hinted.proficiency_demonstrated
    assert kt.proof_line(hinted) == kt.proof_line(miss)


def test_practice_cannot_shorten_proof_uncertainty_gap():
    before = _feed([1.0, 1.0])
    practice = _answer(before, 0.852, "hint", 199.0, eligible=False)
    after = _answer(practice, 1.0, "q2", 200.0)
    direct = _answer(before, 1.0, "q2", 200.0)
    assert (after.elo_theta, after.elo_var) == (direct.elo_theta, direct.elo_var)


def test_wraps_of_the_same_question_count_once():
    before = _feed([1.0], items=["q"])
    proof = AssessmentProof(question_id="q", trust="person-checked", eligible=True, strong=False, unseen=False,
                            confident_eligible=True)
    after = kt.update_skill(before, 1.0, 1.2, "wrapped-q", 9.0, Calibration(), proof=proof)
    assert after.passed_items == before.passed_items
    assert after.proof_checks == 2


def test_ineligible_answer_cannot_complete_a_due_review():
    before = _feed([1.0] * 11)
    assert before.proficiency_demonstrated and before.next_review_day == 12.0
    after = _answer(before, 0.852, "hint", 20.0, eligible=False)
    assert after.proficiency_demonstrated
    assert (after.next_review_day, after.review_k) == (before.next_review_day, before.review_k)


def test_old_json_without_proof_timestamp_loads_at_zero():
    old = kt.init_skill("t", Calibration()).model_dump()
    del old["proof_timestamp_days"]
    assert SkillKTState.model_validate(old).proof_timestamp_days == 0.0


def test_uncertainty_grows_back_after_a_gap():
    s = kt.init_skill("t", Calibration())
    s = _answer(s, 1.0, "q0", 1.0)
    near = _answer(s, 1.0, "q1", 2.0)
    far = _answer(s, 1.0, "q1", 200.0)
    assert far.elo_var > near.elo_var


def test_elo_var_survives_save_and_reload():
    """FP-3: topic state is stored as JSON (student_skill_state.state_json); the uncertainty must round-trip."""
    s = _feed([1.0] * 4)
    assert s.elo_var < settings.CONF_PRIOR_VAR
    back = SkillKTState.model_validate_json(s.model_dump_json())
    assert back.elo_var == s.elo_var and back.elo_theta == s.elo_theta
    assert back.proof_timestamp_days == s.proof_timestamp_days == 4.0


def test_old_rows_without_elo_var_start_at_the_prior(monkeypatch):
    """FP-3: a row saved before elo_var existed loads at CONF_PRIOR_VAR (read from settings, not copied)."""
    import json

    old = json.loads(kt.init_skill("t", Calibration()).model_dump_json())
    del old["elo_var"]
    monkeypatch.setattr(settings, "CONF_PRIOR_VAR", 3.0)
    assert SkillKTState.model_validate_json(json.dumps(old)).elo_var == 3.0
    assert kt.init_skill("t", Calibration()).elo_var == 3.0


def test_a_fresh_start_equals_a_replay_from_the_log():
    """FP-4 (Reset-1): the state is rebuilt from the log on a prior, so a reset and a re-run give equal values."""
    a, b = _feed([1.0, 0.0, 1.0, 1.0]), _feed([1.0, 0.0, 1.0, 1.0])
    assert a.model_dump() == b.model_dump()
    assert a.elo_var != settings.CONF_PRIOR_VAR
    assert kt.init_skill("t", Calibration()).elo_var == settings.CONF_PRIOR_VAR


def test_middle_setting_is_pinned():
    """Proof-3 (3 Dec): the middle setting, chosen on simulated students only."""
    assert settings.CONF_Z == 1.28
    assert settings.CONF_BAR == 0.75
    assert settings.PRESETS["confident"]["proof_rule"] == "confident_elo"
