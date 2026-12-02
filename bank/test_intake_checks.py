"""Tests for bank.intake_checks (no DB, no model, no network)."""
import sys

from bank.intake_checks import CHECK_ORDER, run_checks


def _mcq(**overrides):
    item = {
        "format": "mcq",
        "question_text": "Which city is the capital of France?",
        "options": ["Paris", "Lyon", "Marseille", "Nice"],
        "answer": "A",
        "solution": "Paris is the capital of France.",
        "tolerance": None,
    }
    item.update(overrides)
    return item


def _numeric(**overrides):
    item = {
        "format": "numeric",
        "question_text": "What is the sum of the interior angles of a triangle in degrees?",
        "options": None,
        "answer": 180,
        "solution": "A triangle has interior angles summing to 180 degrees.",
        "tolerance": 0.01,
    }
    item.update(overrides)
    return item


def test_passing_mcq_and_numeric():
    r_mcq = run_checks(_mcq(), consent=True, others=[("q_other", "Unrelated physics question on momentum.")])
    assert r_mcq["passed"] is True
    assert r_mcq["failed"] == []
    assert list(r_mcq["results"].keys()) == list(CHECK_ORDER)
    assert all(v["ok"] for v in r_mcq["results"].values())
    assert r_mcq["warnings"] == []
    assert r_mcq["nearest"] == []

    r_num = run_checks(_numeric(), consent=True, others=[])
    assert r_num["passed"] is True
    assert r_num["failed"] == []
    assert r_num["warnings"] == []
    assert "litellm" not in sys.modules


def test_consent_fails_alone():
    res = run_checks(_numeric(), consent=False, others=[])
    assert res["passed"] is False
    assert res["failed"] == ["consent"]


def test_shape_fails_alone_for_unsupported_format():
    res = run_checks(_numeric(format="short", answer="180"), consent=True, others=[])
    assert res["passed"] is False
    assert res["failed"] == ["shape"]


def test_size_fails_alone():
    long_text = "x " * 1001  # > 2000 chars, non-empty
    res = run_checks(_numeric(question_text=long_text), consent=True, others=[])
    assert res["passed"] is False
    assert res["failed"] == ["size"]

    res_opt = run_checks(_mcq(options=["Paris", "Lyon", "Marseille", "a" * 2001]), consent=True, others=[])
    assert res_opt["failed"] == ["size"]

    res_sol = run_checks(_numeric(solution="s" * 2001), consent=True, others=[])
    assert res_sol["failed"] == ["size"]


def test_answer_leak_fails_alone_mcq_option_in_stem():
    item = _mcq(question_text="Which city is Paris, the capital of France?")
    res = run_checks(item, consent=True, others=[])
    assert res["passed"] is False
    assert res["failed"] == ["answer_leak"]


def test_answer_leak_fails_alone_phrase():
    res = run_checks(
        _numeric(question_text="Compute 6 * 7. The answer is 42.", answer=42),
        consent=True,
        others=[],
    )
    assert res["passed"] is False
    assert res["failed"] == ["answer_leak"]

    res_ans = run_checks(
        _numeric(question_text="Compute 6 * 7, ans is 42.", answer=42),
        consent=True,
        others=[],
    )
    assert res_ans["failed"] == ["answer_leak"]


def test_numeric_answer_in_stem_is_warning_only():
    item = _numeric(question_text="A car travels 180 km in 3 hours. What is the distance in km?", answer=180)
    res = run_checks(item, consent=True, others=[])
    assert res["passed"] is True
    assert res["failed"] == []
    assert res["warnings"]


def test_personal_info_fails_alone():
    for text in (
        "Contact student@example.com for details.",
        "Call +91 9876543210 for hints.",
        "Submitted by 2201ME01 in class.",
    ):
        res = run_checks(_numeric(question_text=f"Solve 2 + 2. {text}", answer=4), consent=True, others=[])
        assert res["passed"] is False
        assert res["failed"] == ["personal_info"]

    res_sol = run_checks(_numeric(solution="Roll: 2201ME01"), consent=True, others=[])
    assert res_sol["failed"] == ["personal_info"]


def test_restricted_source_fails_alone():
    res = run_checks(
        _numeric(question_text="Solve 2 + 2. Source: funda-restricted-canary-7f3a.", answer=4),
        consent=True,
        others=[],
    )
    assert res["passed"] is False
    assert res["failed"] == ["restricted_source"]


def test_duplicate_exact_and_near_copy_fail_alone():
    stem = "Calculate the kinetic energy of a 2 kg mass moving at 3 m/s."
    res_exact = run_checks(
        _numeric(question_text="  calculate  the  kinetic energy of a 2 kg mass moving at 3 m/s. "),
        consent=True,
        others=[("q_1", stem)],
    )
    assert res_exact["passed"] is False
    assert res_exact["failed"] == ["duplicate"]
    assert res_exact["nearest"][0]["id"] == "q_1"
    assert res_exact["nearest"][0]["score"] == 1.0

    # 11 of 13 union tokens shared -> Jaccard = 11 / 13 = 0.846 >= 0.8
    near_other = "Calculate the kinetic energy of a 5 kg mass moving at 3 m/s."
    res_near = run_checks(
        _numeric(question_text="Calculate the kinetic energy of a 2 kg mass moving at 3 m/s."),
        consent=True,
        others=[("q_2", near_other)],
    )
    assert res_near["passed"] is False
    assert res_near["failed"] == ["duplicate"]


def test_reworded_passes_and_appears_in_nearest():
    item_text = "Find the kinetic energy of a body with mass 2 kg and speed 3 m/s."
    reworded_other = "Determine the kinetic energy for an object of mass 2 kg moving at speed 3 m/s."
    others = [
        ("q_match", reworded_other),
        ("q_unrelated", "What is the boiling point of water at standard atmospheric pressure?"),
    ]
    res = run_checks(_numeric(question_text=item_text), consent=True, others=others)
    assert res["passed"] is True
    assert res["failed"] == []
    assert len(res["nearest"]) == 1
    assert res["nearest"][0]["id"] == "q_match"
    assert 0.4 <= res["nearest"][0]["score"] < 0.8
    assert "litellm" not in sys.modules


def test_short_correct_option_in_stem_is_not_a_leak():
    item = {"format": "mcq", "question_text": "A stack is filled by pushing 1, 2, 3 in order. What is the first value popped?",
            "options": ["1", "2", "3", "none"], "answer": "C", "solution": "Last in, first out, so 3 comes off first."}
    res = run_checks(item, True, [])
    assert "answer_leak" not in res["failed"]
