"""The ordinance's rules (clause numbers in experiments/prototype_1/ordinance.py): each one is caught by the verifier
and held by the planner. Tests on the real graph skip when it isn't pulled."""

from __future__ import annotations

import copy
import json

import pytest

from experiments.prototype_1 import ordinance as O
from experiments.prototype_1 import realdata as R
from experiments.prototype_1.event_store import Store
from experiments.prototype_1.graph import KnowledgeGraph, fixed_load, mock_seed
from experiments.prototype_1.orchestrator import Buddy
from experiments.prototype_1.rules import DEFAULT_RULES, REAL_RULES
from experiments.prototype_1.schemas import Calibration, StudentProfile
from experiments.prototype_1.verify import verify_plan


def _world(core_credits: float = 0.0, core_hours: float = 0.0, sem: int = 2):
    seed, students = mock_seed()
    seed = copy.deepcopy(seed)
    if core_credits:
        seed["courses"].append(
            dict(code="CORE1", title="Core", credits=core_credits, semester_offered="Both", course_type="Core",
                 semester=sem, weekly_workload_hrs=core_hours, teaches={})
        )
    kg = KnowledgeGraph(seed)
    profile = StudentProfile(**{**students[0], "student_id": "t"}) if isinstance(students[0], dict) else students[0]
    return kg, profile, seed, students


def _plan(kg, profile, codes, sem):
    return {"semesters": {str(sem): codes}}


def test_ordinance_credits_are_twice_the_graphs():
    assert O.to_graph_credits(50) == 25
    assert REAL_RULES["max_total_credits_per_sem"] == 25
    assert REAL_RULES["max_contact_hours_per_sem"] == 32
    assert DEFAULT_RULES["max_total_credits_per_sem"] is None  # the mock seed has no institute rule


def test_every_real_course_is_half_the_ordinance_credits():
    kglib = pytest.importorskip("experiments.kg.kglib")
    if not (kglib.BASE / "SOURCE.json").exists():
        pytest.skip("run experiments/kg/pull.sh")
    for prog in kglib.PROGRAMS:
        for c in kglib.load(prog)["courses"]:
            l, t, p = (float(x) for x in c["ltpc"].split("-")[:3])
            assert 2 * l + 2 * t + p == pytest.approx(O.CREDIT_SCALE ** -1 * c["credits"]), c["course_id"]


def test_total_credit_cap_counts_the_programmes_own_courses():
    kg, profile, *_ = _world(core_credits=20, core_hours=10)
    codes = [c for c, k in kg.courses.items() if k.course_type != "Core" and k.credits >= 4][:1]
    assert codes, "the mock seed needs a 4-credit course"
    sem = kg.courses["CORE1"].semester  # 2
    profile = profile.model_copy(update=dict(current_semester=1, last_semester=8, cgpa=10.0, next_sem_credit_headroom=99,
                                             completed_courses={}))
    plan = _plan(kg, profile, codes, sem)
    assert not [v for v in verify_plan(plan, profile, kg, {}, {"max_total_credits_per_sem": 25}) if "in total" in v]
    over = [v for v in verify_plan(plan, profile, kg, {}, {"max_total_credits_per_sem": 22}) if "in total" in v]
    assert over and "over the cap of 22" in over[0]


def test_contact_hours_cap():
    kg, profile, *_ = _world(core_credits=1, core_hours=30)
    code = next(c for c, k in kg.courses.items() if k.course_type != "Core" and k.weekly_workload_hrs >= 3)
    profile = profile.model_copy(update=dict(current_semester=1, cgpa=10.0, next_sem_credit_headroom=99, completed_courses={}))
    plan = _plan(kg, profile, [code], 2)
    assert any("contact hours" in v for v in verify_plan(plan, profile, kg, {}, {"max_contact_hours_per_sem": 32}))
    assert not any("contact hours" in v for v in verify_plan(plan, profile, kg, {}, {"max_contact_hours_per_sem": 40}))


def test_fixed_load_skips_completed_and_planned_core():
    kg, *_ = _world(core_credits=6, core_hours=9)
    assert fixed_load(kg, {}, 2, set()) == (6, 9)
    assert fixed_load(kg, {"CORE1": 0.8}, 2, set()) == (0, 0)
    assert fixed_load(kg, {}, 2, {"CORE1"}) == (0, 0)
    assert fixed_load(kg, {}, 3, set()) == (0, 0)  # a semester the programme puts nothing in


def test_solver_holds_the_cap_it_is_given():
    seed, students = mock_seed()
    kg = KnowledgeGraph(seed)
    st = Store(kg, Calibration())
    st.reset_all(students)
    buddy = Buddy(st, rules={"max_total_credits_per_sem": 3.0})
    buddy.initial_plan("riya")  # raises PlanInvalid if the verifier disagrees with the solver
    _, plan = st.latest_plan("riya")
    assert plan["semesters"], "the cap must leave something plannable, or this test proves nothing"
    for cs in plan["semesters"].values():
        assert sum(kg.courses[c].credits for c in cs) <= 3.0


def test_real_seed_puts_first_year_before_third_year():
    kglib = pytest.importorskip("experiments.kg.kglib")
    if not (kglib.BASE / "SOURCE.json").exists():
        pytest.skip("run experiments/kg/pull.sh")
    seed = R.build_seed(kglib.load("cse"))
    first = {c["code"] for c in seed["courses"] if c["semester"] <= O.FIRST_YEAR_LAST_SEM and c["course_type"] == "Core"}
    third = [c for c in seed["courses"] if c["semester"] >= O.THIRD_YEAR_FIRST_SEM]
    assert first and third
    for c in third:
        assert first - {c["code"]} <= set(c["prereqs"]), c["code"]
    assert all(not c["prereqs"] or c["semester"] >= O.THIRD_YEAR_FIRST_SEM for c in seed["courses"])


def test_an_f_is_not_a_completed_course():
    kglib = pytest.importorskip("experiments.kg.kglib")
    if not (kglib.BASE / "SOURCE.json").exists():
        pytest.skip("run experiments/kg/pull.sh")
    kg = KnowledgeGraph(R.build_seed(kglib.load("cse")))
    code = sorted(kg.courses)[0]
    p = {"id": "x", "programme": {"name": "p"}, "year": 2, "cgpa": {"value": 7.0}, "semester": 3,
         "goal": {"type": "sde"}, "skill_claims": [],
         "constraints": {"open_elective_slots_left": {"value": 1}, "credit_headroom_next_sem": {"value": 3},
                         "hours_per_week": {"value": 8}}}
    aliases = {"REAL1": code}
    for gp, kept in ((0, False), (4, True), (None, True)):
        p["courses_completed"] = [{"code": "REAL1", "grade_point": gp}]
        assert (code in R.profile_dict(p, kg, {}, aliases)["completed_courses"]) is kept


def test_core_course_moved_to_another_term_is_not_counted_twice():
    """Regression: a core course planned outside its home term was counted as fixed load there as well,
    so the verifier rejected plans the solver had accepted (11 of 63 real students)."""
    kg, profile, *_ = _world(core_credits=6, core_hours=9, sem=2)
    plan = {"semesters": {"2": [], "3": ["CORE1"]}}
    rules = {**DEFAULT_RULES, "max_total_credits_per_sem": 6.0, "max_contact_hours_per_sem": 9.0}
    assert not [v for v in verify_plan(plan, profile, kg, {}, rules) if "in total over" in v or "contact hours" in v]


def test_unplanned_core_course_still_counts_where_the_programme_puts_it():
    kg, profile, *_ = _world(core_credits=6, core_hours=9, sem=2)
    plan = {"semesters": {"2": [], "3": []}}
    rules = {**DEFAULT_RULES, "max_total_credits_per_sem": 5.0}
    assert any("semester 2" in v and "in total over" in v for v in verify_plan(plan, profile, kg, {}, rules))


def test_core_course_moved_to_another_term_is_not_counted_twice():
    """Regression: a core course planned outside its home term was counted as fixed load there as well,
    so the verifier rejected plans the solver had accepted (11 of 63 real students)."""
    kg, profile, *_ = _world(core_credits=6, core_hours=9, sem=2)
    plan = {"semesters": {"2": [], "3": ["CORE1"]}}
    rules = {**DEFAULT_RULES, "max_total_credits_per_sem": 6.0, "max_contact_hours_per_sem": 9.0}
    assert not [v for v in verify_plan(plan, profile, kg, {}, rules) if "in total over" in v or "contact hours" in v]


def test_unplanned_core_course_still_counts_where_the_programme_puts_it():
    kg, profile, *_ = _world(core_credits=6, core_hours=9, sem=2)
    plan = {"semesters": {"2": [], "3": []}}
    rules = {**DEFAULT_RULES, "max_total_credits_per_sem": 5.0}
    assert any("semester 2" in v and "in total over" in v for v in verify_plan(plan, profile, kg, {}, rules))
