from experiments.prototype_1_3.graph import mock_seed
from experiments.prototype_1_3.t144_adaptation_comparison import _run_one


def test_sprint_keeps_exam_relevant_items_and_exam_boundary_fires():
    seed, students = mock_seed()
    student = students[0]

    control = _run_one(seed, student, "fixture", 0, "trigger_off", 10.0)
    weak_mock = _run_one(seed, student, "fixture", 0, "weak_mock", 10.0)
    near_exam = _run_one(seed, student, "fixture", 0, "days_to_exam", 10.0)

    assert weak_mock["exam_relevant_items_in_week"] >= control["exam_relevant_items_in_week"]
    assert weak_mock["sprint_deferred_count"] == 0
    assert near_exam["sprint_reason"] == "days_to_exam"
    assert near_exam["week_finishes_before_exam"] is True
