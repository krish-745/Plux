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


def test_ordinance_credits_are_the_graphs_own():
    assert O.to_graph_credits(28) == 28
    assert REAL_RULES["max_total_credits_per_sem"] == 28  # 8.4(b)
    assert O.MIN_CREDITS_PER_SEM == 16
    assert REAL_RULES["max_contact_hours_per_sem"] == 32
    assert DEFAULT_RULES["max_total_credits_per_sem"] is None  # the mock seed has no institute rule


def test_every_real_course_has_the_ordinance_credits():  # 7.1: L + T + 0.5 P
    kglib = pytest.importorskip("experiments.kg.kglib")
    if not (kglib.BASE / "SOURCE.json").exists():
        pytest.skip("run experiments/kg/pull.sh")
    # CSX65 (internship) is 0-0-12 for 3 credits in graph 1d32a5d: not lecture-based, stream 4 to confirm
    not_lecture = {"CSX65"}
    for prog in kglib.PROGRAMS:
        for c in kglib.load(prog)["courses"]:
            if c["course_id"] in not_lecture:
                continue
            l, t, p = (float(x) for x in c["ltpc"].split("-")[:3])
            assert l + t + p / 2 == pytest.approx(c["credits"] / O.CREDIT_SCALE), c["course_id"]


def test_total_credit_cap_counts_the_programmes_own_courses():
    kg, profile, *_ = _world(core_credits=20, core_hours=10)
    codes = [c for c, k in kg.courses.items() if k.course_type != "Core" and k.credits >= 4][:1]
    assert codes, "the mock seed needs a 4-credit course"
    sem = kg.courses["CORE1"].semester  # 2
    profile = profile.model_copy(update=dict(current_semester=1, last_semester=8, cgpa=10.0, next_sem_credit_headroom=99,
                                             completed_courses={}))
    plan = _plan(kg, profile, codes, sem)
    assert not [v for v in verify_plan(plan, profile, kg, {}, {"max_total_credits_per_sem": 28}) if "in total" in v]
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
    first -= R.NOT_YET_ON_STUDENT_RECORDS  # IKX01: see realdata.py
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


# --- 12.1(a), 19.1(c): the CPI line of 5.0 ---

@pytest.mark.parametrize(
    "cpi, earlier, level",
    [(8.0, 0, "ok"), (5.5, 0, "ok"), (5.49, 0, "watch"), (5.0, 0, "watch"), (4.99, 0, "below"),
     (4.99, 1, "may_not_continue"), (6.0, 1, "ok"), (None, 0, "unknown")],
)
def test_standing_levels(cpi, earlier, level):
    assert O.standing(cpi, earlier)["level"] == level


def test_standing_sentences_name_the_cpi_and_the_rule():
    assert O.standing_sentence(O.standing(7.0)) == ""
    assert O.standing_sentence(O.standing(None)) == ""
    assert "5.20" in O.standing_sentence(O.standing(5.2)) and "close to" in O.standing_sentence(O.standing(5.2))
    below = O.standing_sentence(O.standing(4.6))
    assert "4.60" in below and "recommends" in below and "approves" in below
    assert "second semester in a row" in O.standing_sentence(O.standing(4.6, 1))


def _buddy_with_cpi(cpi, known=True, earlier=0):
    seed, students = mock_seed()
    students = [{**s, "cgpa": cpi, "cgpa_known": known, "consecutive_low_cpi_semesters": earlier}
                if s["student_id"] == "riya" else s for s in students]
    st = Store(KnowledgeGraph(seed), Calibration())
    st.reset_all(students)
    return Buddy(st)


def test_a_student_near_the_line_is_warned_and_the_plan_still_stands():
    from experiments.prototype_1 import narrate
    b = _buddy_with_cpi(5.2)
    out = b.initial_plan("riya")  # verified inside: a warning never makes a plan invalid
    _, plan = b.store.latest_plan("riya")
    assert plan["standing"]["level"] == "watch"
    assert out["delta"].standing and "close to" in out["explanation"]["text"]
    seen = []

    class Spy:
        def complete_text(self, system, user):
            seen.append(user)
            return "Your plan changed."

    result = narrate.narrate(out["delta"], Spy())
    assert seen and "standing" not in seen[0] and "5.2" not in seen[0]  # written in code, never sent to the model
    assert "close to" in result["text"]  # and still said


def test_a_student_under_the_line_gets_the_stronger_warning():
    assert "recommends" in _buddy_with_cpi(4.6).initial_plan("riya")["explanation"]["text"]
    assert "second semester in a row" in _buddy_with_cpi(4.6, earlier=1).initial_plan("riya")["explanation"]["text"]


def test_no_warning_when_the_cpi_is_fine_or_not_disclosed():
    for cpi, known in ((8.0, True), (0.0, False)):  # 0.0 is the placeholder for "not disclosed"
        assert "CPI" not in _buddy_with_cpi(cpi, known).initial_plan("riya")["explanation"]["text"]


def test_the_verifier_rejects_a_wrong_standing():
    b = _buddy_with_cpi(5.2)
    b.initial_plan("riya")
    _, plan = b.store.latest_plan("riya")
    profile, S = b.store.profile("riya"), b.store.states("riya")
    assert not [v for v in verify_plan(plan, profile, b.kg, S, DEFAULT_RULES) if "standing" in v]
    plan = {**plan, "standing": {"level": "ok", "cpi": 5.2, "line": 5.0}}
    assert any("standing" in v for v in verify_plan(plan, profile, b.kg, S, DEFAULT_RULES))


@pytest.mark.parametrize(("semester", "cpi", "known", "status"), [
    (4, 9.0, True, "ineligible_semester"), (5, 7.99, True, "ineligible_cpi"),
    (5, 8.0, True, "eligible_to_apply"), (5, 0.0, False, "cpi_required"),
])
def test_overload_application_boundary(semester, cpi, known, status):
    _, profile, *_ = _world()
    profile = profile.model_copy(update=dict(current_semester=semester, cgpa=cpi, cgpa_known=known))
    assert O.overload_status(profile, semester)["status"] == status


@pytest.mark.parametrize(
    "mode, cpi, expected_count",
    [("overload", 8.0, 1), ("same_minor", 7.5, 2), ("different_minors", 7.5, 1)],
)
def test_extra_approvals_and_minor_limit(mode, cpi, expected_count):
    from experiments.prototype_1 import macro

    kg, profile, *_ = _world()
    kg.programme = profile.programme
    codes = [c.code for c in kg.courses.values() if c.semester_offered in ("Both", "Odd")
             and not c.prereqs and not c.elective_slot][:2]
    a, b = codes
    second_term = 7 if mode == "different_minors" else 5
    approval = {
        "overload": {"approved_overloads": {5: a}},
        "same_minor": {"approved_minor_additions": {5: {a: "physics", b: "physics"}}},
        "different_minors": {"approved_minor_additions": {5: {a: "physics"}, 7: {b: "optics"}}},
    }[mode]
    profile = profile.model_copy(update=dict(current_semester=5, last_semester=second_term, cgpa=cpi,
        completed_courses={}, next_sem_credit_headroom=0, **approval))
    rules = {**REAL_RULES, "max_total_credits_per_sem": 0, "max_contact_hours_per_sem": 0}
    goal = kg.goals[profile.goal_id]
    from experiments.prototype_1.schemas import SkillKTState
    states = {t: SkillKTState(skill_id=t, alpha=1, beta=1, p_mastery=0.5) for t in kg.micro}
    result = macro.solve_macro(profile, goal, kg, states, [macro.Request(a, 5), macro.Request(b, second_term)], rules)
    assert sum(map(len, result.semesters.values())) == expected_count
    assert not verify_plan({"semesters": result.semesters}, profile, kg, states, rules)
    both = {5: [a, b]} if second_term == 5 else {5: [a], second_term: [b]}
    violations = verify_plan({"semesters": both}, profile, kg, states, rules)
    if mode != "same_minor":
        assert any(("overload" if mode == "overload" else "only one minor") in v for v in violations)
