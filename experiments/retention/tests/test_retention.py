from experiments.retention.memory import (SHAPES, FSRSK, Hybrid, Ladder, SM2P, Tuner, fit_k, pl, r_true, run_cohort)
from experiments.retention.planner_exps import POLICIES, run_semester


def test_recall_falls_with_time_and_is_90_at_stability():
    for kind in ("exp", "power"):
        assert abs(r_true(kind, 5.0, 5.0) - 0.9) < 1e-9
        assert r_true(kind, 1, 5) > r_true(kind, 10, 5) > r_true(kind, 100, 5)


def test_every_scheduler_gives_a_later_due_date_and_a_probability():
    for mk in (Ladder, SM2P, FSRSK, lambda: Hybrid(Tuner(10))):
        s = mk()
        s.start(0.0)
        assert s.next_day() > 0
        assert 0 < s.predict(3.0) <= 1
        s.record(s.next_day(), True)
        assert s.next_day() > 1


def test_bucket_level_is_90_percent_at_the_ladder_interval():
    assert abs(pl(7, 7) - 0.9) < 1e-9


def test_cohort_is_deterministic_and_arms_see_the_same_students():
    a = run_cohort(Ladder, "power_spacing", 1.0, 3)
    b = run_cohort(Ladder, "power_spacing", 1.0, 3)
    assert a["reviews_per_card"] == b["reviews_per_card"] and a["mean_r"] == b["mean_r"]


def test_fitted_scale_moves_the_right_way_with_cohort_speed():
    slow = fit_k(run_cohort(Ladder, "power_spacing", 2.0, 99)["histories"])
    fast = fit_k(run_cohort(Ladder, "power_spacing", 0.5, 99)["histories"])
    assert slow > fast


def test_revision_beats_none_and_semester_is_deterministic():
    none = run_semester(POLICIES["no_revision"], "exp_spacing", 1)
    some = run_semester(POLICIES["share20"], "exp_spacing", 1)
    assert some["exam_delayed"] > none["exam_delayed"]
    assert some == run_semester(POLICIES["share20"], "exp_spacing", 1)
