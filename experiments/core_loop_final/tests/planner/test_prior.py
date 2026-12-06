"""The starting guess (ONBOARDING.md 4): the combiner and each source, as pure functions (the suite still runs only
with Postgres up: conftest)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from experiments.core_loop_final.planner import prior
from experiments.core_loop_final.planner.config import Config

CFG = Config()
T0 = datetime(2026, 7, 1, 9, tzinfo=UTC)
B = 0.4  # a skill's reference difficulty


def g(grade, course="C1", days=30):
    return prior.CourseGrade(course, grade, T0 - timedelta(days=days))


def test_nothing_known_is_the_typical_student():
    p = prior.initial(prior.Inputs(B), CFG)
    assert p.theta == pytest.approx(B + CFG.mu_pop) and p.var == pytest.approx(CFG.sigma_pop ** 2)
    assert p.source == "none"


def test_one_grade_is_the_conditional_normal():
    """theta0 = b_ref + mu + rho * sigma * z, fog sigma^2 (1 - rho^2), rho = rho_grade * depth."""
    p = prior.initial(prior.Inputs(B, grades=(g(0.85),)), CFG)
    rho, z = CFG.rho_grade * CFG.depth_default, (0.85 - CFG.grade_mean) / CFG.grade_sd
    assert p.theta == pytest.approx(B + CFG.mu_pop + rho * CFG.sigma_pop * z)
    assert p.var == pytest.approx(CFG.sigma_pop ** 2 * (1 - rho ** 2))
    assert p.source == "grade:C1"


def test_a_typical_grade_keeps_the_mean_and_narrows_the_fog():
    p = prior.initial(prior.Inputs(B, grades=(g(CFG.grade_mean),)), CFG)
    assert p.theta == pytest.approx(B) and p.var < CFG.sigma_pop ** 2


def test_better_grades_start_higher_and_weak_grades_lower():
    t = [prior.initial(prior.Inputs(B, grades=(g(x),)), CFG).theta for x in (0.3, 0.6, 0.9)]
    assert t[0] < B < t[2] and t[0] < t[1] < t[2]


def test_two_grades_are_surer_than_one_but_never_below_the_floor():
    one = prior.initial(prior.Inputs(B, grades=(g(0.9),)), CFG)
    two = prior.initial(prior.Inputs(B, grades=(g(0.9), g(0.9, "C2"))), CFG)
    many = prior.initial(prior.Inputs(B, grades=tuple(g(0.95, f"C{i}") for i in range(20))), CFG)
    assert two.var < one.var and two.theta > one.theta
    assert many.var == pytest.approx(CFG.var_floor_prior)
    assert "grade:C1" in two.source and "grade:C2" in two.source


def test_depth_zero_changes_nothing():
    cfg = replace(CFG, depth_default=0.0)
    assert prior.initial(prior.Inputs(B, grades=(g(0.95),)), cfg).theta == pytest.approx(B)


def test_strongest_mode_keeps_one_source():
    cfg = replace(CFG, prior_mode="strongest")
    p = prior.initial(prior.Inputs(B, grades=(g(0.9), g(0.9, "C2"))), cfg)
    assert p.source == "grade:C1" and p.var == pytest.approx(CFG.sigma_pop ** 2 * (1 - CFG.rho_grade ** 2))


def test_an_earlier_compulsory_course_pulls_up_a_little():
    p = prior.initial(prior.Inputs(B, probably_passed=("CORE1",)), CFG)
    real = prior.initial(prior.Inputs(B, grades=(g(0.95),)), CFG)
    assert B < p.theta < real.theta and real.var < p.var < CFG.sigma_pop ** 2
    assert p.source == "programme:CORE1"


def test_prerequisites_pull_one_way():
    """A weak basic pulls down firmly; an equally strong one pulls up only gently."""
    weak = prior.initial(prior.Inputs(B, prereqs=(prior.Tested("p", -1.0, 0.3),)), CFG)
    strong = prior.initial(prior.Inputs(B, prereqs=(prior.Tested("p", 1.0, 0.3),)), CFG)
    assert (B - weak.theta) > 2 * (strong.theta - B) > 0


def test_the_students_own_level_pulls_and_shrinks():
    many = tuple(prior.Tested(f"k{i}", 1.0, 0.3) for i in range(10))
    few = many[:1]
    p_many = prior.initial(prior.Inputs(B, self_all=many), CFG)
    p_few = prior.initial(prior.Inputs(B, self_all=few), CFG)
    assert B < p_few.theta < p_many.theta
    assert p_few.theta - B < 0.15  # one lucky skill barely moves it
    assert p_many.source == "self:all"


def test_an_area_level_wins_over_the_overall_level():
    area = (prior.Tested("a", -1.0, 0.3),) * 5
    everyone = area + tuple(prior.Tested(f"k{i}", 1.5, 0.3) for i in range(20))
    p = prior.initial(prior.Inputs(B, self_area=area, self_all=everyone), CFG)
    assert p.theta < B and p.source == "self:area"


def test_no_tested_answers_no_pull():
    assert prior.own_level((), CFG) is None
    assert prior.initial(prior.Inputs(B, self_area=(), self_all=()), CFG).source == "none"


def test_claims_pull_only_when_switched_on():
    x = prior.Inputs(B, claim="confident")
    assert prior.initial(x, CFG).source == "none"
    on = prior.initial(x, replace(CFG, claims_pull=True))
    assert on.theta > B and on.source == "claim:confident"
    never = prior.initial(prior.Inputs(B, claim="never"), replace(CFG, claims_pull=True))
    assert never.theta < B


def test_spreading_moves_the_start_and_keeps_a_minimum_fog():
    right = prior.Spread("j", 1.0, 0.4, 0.5)
    wrong = prior.Spread("j", 0.0, 0.4, -0.5)
    up = prior.initial(prior.Inputs(B, spread=(right,)), CFG)
    down = prior.initial(prior.Inputs(B, spread=(wrong,)), CFG)
    assert down.theta < B < up.theta and up.source == "spread"
    flood = prior.initial(prior.Inputs(B, spread=(right,) * 200), CFG)
    assert flood.var >= CFG.var_floor_prior


def test_the_fog_never_exceeds_the_ceiling():
    weak_prereq = prior.Tested("p", -3.0, 5.0)
    assert prior.initial(prior.Inputs(B, prereqs=(weak_prereq,)), CFG).var <= CFG.var_max


def test_a_course_card_follows_the_grade():
    assert prior.course_card((), CFG) is None
    assert prior.course_card((g(0.9),), CFG)[0] == 4
    assert prior.course_card((g(0.7),), CFG)[0] == 3
    assert prior.course_card((g(0.4),), CFG)[0] == 2
    assert prior.course_card((g(0.4, "A", 400), g(0.9, "B", 10)), CFG) == (4, T0 - timedelta(days=10))
