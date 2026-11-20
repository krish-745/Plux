"""Sprint 3: triggers, micro adapter (RA4KT + TSPP, baseline), macro solver, verifier."""

import ast
from pathlib import Path

import pytest

from experiments.prototype_1_3 import macro, micro, triggers
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.normalizer import normalize_signal
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent
from experiments.prototype_1_3.verify import verify_plan

HERE = Path(__file__).resolve().parents[1]


@pytest.fixture
def world():
    seed, students = mock_seed()
    kg = KnowledgeGraph(seed)
    st = Store(kg, Calibration())
    st.reset_all(students)
    return kg, st


def quiz(student, node, score, t, signal="diagnostic_quiz"):
    return EvidenceEvent(
        event_id=0,
        student_id=student,
        node_id=node,
        signal_type=signal,
        raw_score=score,
        timestamp_days=t,
        time_spent_mins=10,
        expected_time_mins=10,
    )


def detect(kg, st, e):
    e, prev, new = st.append_event(e)
    y, _, _ = normalize_signal(e)
    goal = kg.goals[st.profile(e.student_id).goal_id]
    return [t.code for t in triggers.detect_triggers(prev, new, e, y, goal)]


# ---- triggers ----


def test_two_misses_fire_t2(world):
    kg, st = world
    assert triggers.T2 in detect(kg, st, quiz("riya", "micro_recursion", 35, 1))
    codes = detect(kg, st, quiz("riya", "micro_recursion", 30, 2))
    assert codes[0] == triggers.T2
    assert st.state("riya", "micro_recursion").consecutive_misses == 2


def test_strong_run_fires_t1_once(world):
    kg, st = world
    fired = [detect(kg, st, quiz("riya", "micro_arrays", 96, t)) for t in range(6)]
    t1 = [i for i, c in enumerate(fired) if triggers.T1 in c]
    assert len(t1) == 1, fired


def test_completion_without_proof_fires_t3(world):
    kg, st = world
    assert detect(kg, st, quiz("riya", "micro_trees", 0, 1, signal="module_completion")) == [triggers.T3]


def test_divergence_fires_t4_after_four_weak_results(world):
    kg, st = world
    codes = [detect(kg, st, quiz("meher", "micro_recursion", 30, t)) for t in range(4)]
    assert triggers.T4 not in codes[2] and triggers.T4 in codes[3]


# ---- micro ----


def _struggle(kg, st):
    for t, s in enumerate([35, 30]):
        st.append_event(quiz("riya", "micro_recursion", s, t))
    return st.states("riya")


def test_remediation_is_foundations_first_and_deterministic(world):
    kg, st = world
    S = _struggle(kg, st)
    a = micro.remediation_path("micro_recursion", kg, S)
    b = micro.remediation_path("micro_recursion", kg, S)
    assert a == b
    assert a["path"][-1] == "micro_recursion"
    assert a["path"] == ["micro_arrays", "micro_pointers", "micro_call_stack", "micro_recursion"]
    assert a["selected"], "spec A must not return an empty set when weak prerequisites exist"


def test_ra4kt_picks_fewer_than_baseline_when_target_is_close():
    # a target already near ready needs only its nearest weak prerequisite
    seed, students = mock_seed()
    kg = KnowledgeGraph(seed)
    st = Store(kg, Calibration())
    st.reset_all(students)
    S = st.states("meher")  # no course priors: every prerequisite is weak
    S["micro_recursion"] = S["micro_recursion"].model_copy(update={"p_mastery": 0.75})
    ra = micro.remediation_path("micro_recursion", kg, S)
    base = micro.remediation_path("micro_recursion", kg, S, "baseline")
    assert len(ra["path"]) < len(base["path"])
    assert ra["path"][-2] == "micro_call_stack"  # the nearest one survives
    assert ra["f_after"] >= micro.READY


def test_proven_prerequisites_are_locked(world):
    kg, st = world
    for t in range(6):
        st.append_event(quiz("riya", "micro_call_stack", 97, t))
    S = _struggle(kg, st)
    assert S["micro_call_stack"].proficiency_demonstrated
    for method in ("ra4kt", "baseline"):
        assert "micro_call_stack" not in micro.remediation_path("micro_recursion", kg, S, method)["path"]


def test_tspp_repairs_a_bad_order(world):
    kg, _ = world
    order, repaired = micro.tspp_order(
        "micro_graphs_discrete", ["micro_sets_logic", "micro_arrays", "micro_recursion"], kg
    )
    pos = {k: i for i, k in enumerate(order)}
    assert pos["micro_sets_logic"] < pos["micro_graphs_discrete"] and pos["micro_arrays"] < pos["micro_recursion"]
    assert order[-1] == "micro_graphs_discrete"
    assert isinstance(repaired, bool)


def test_week_puts_remediation_first_and_defers_dependents(world):
    kg, st = world
    S = _struggle(kg, st)
    p = st.profile("riya")
    path = micro.remediation_path("micro_recursion", kg, S)["path"]
    w = micro.build_week(p, kg.goals[p.goal_id], kg, S, {"micro_recursion": path})
    reasons = [b["reason"] for b in w["blocks"]]
    assert reasons[: len(path)] == ["REMEDIATE:micro_recursion"] * len(path)
    assert "micro_trees" in w["deferred"] and "micro_dp_memoization" in w["deferred"]
    for b in w["blocks"]:
        if b["reason"].startswith("REMEDIATE"):
            kinds = [i["activity"] for i in b["items"]]
            assert "active_exercise" in kinds and "quiz_item" in kinds
    assert w["minutes"] <= w["budget_minutes"]


def test_completed_course_topics_get_a_bridge_not_a_lesson(world):
    kg, st = world
    p = st.profile("riya")
    S = st.states("riya")
    w = micro.build_week(p, kg.goals[p.goal_id], kg, S, {})
    first = w["blocks"][0]
    assert first["micro"] == "micro_arrays" and first["reason"] == "BRIDGE_VERIFY"
    assert sum(i["minutes"] for i in first["items"]) == micro.BRIDGE_MINUTES


def test_t1_prunes_a_proven_topic(world):
    kg, st = world
    p = st.profile("meher")
    goal = kg.goals[p.goal_id]
    before = micro.build_week(p, goal, kg, st.states("meher"), {})
    assert any(b["micro"] == "micro_arrays" for b in before["blocks"])
    for t in range(6):
        st.append_event(quiz("meher", "micro_arrays", 97, t))
    after = micro.build_week(p, goal, kg, st.states("meher"), {})
    assert not any(b["micro"] == "micro_arrays" for b in after["blocks"])


# ---- macro ----


def _macro(st, kg, student="riya", **kw):
    p = st.profile(student)
    return macro.solve_macro(p, kg.goals[p.goal_id], kg, st.states(student), **kw), p


def test_riya_plan_is_valid_and_honest_about_cgpa(world):
    kg, st = world
    r, p = _macro(st, kg)
    assert r.status == "OK"
    assert r.excluded["CS302"].startswith("CGPA_BELOW_MIN")
    assert "micro_sql_joins" in r.self_paced  # the weekly pool covers what no course can
    assert verify_plan({"semesters": r.semesters}, p, kg, st.states("riya"), macro.DEFAULT_RULES) == []
    assert sum(1 for cs in r.semesters.values() for c in cs) <= p.remaining_open_electives


def test_impossible_request_returns_mus_and_closest_valid_plan(world):
    kg, st = world
    r, p = _macro(st, kg, requests=[macro.Request("MA204", 5), macro.Request("CS201", 5)])
    assert r.status == "INFEASIBLE_RELAXED"
    assert r.mus == ["MUTEX_CS201_MA204", "USER_PLACE_CS201_S5", "USER_PLACE_MA204_S5"]
    assert len(r.dropped_requests) == 1
    assert verify_plan({"semesters": r.semesters}, p, kg, st.states("riya"), macro.DEFAULT_RULES) == []


def test_credit_cap_conflict(world):
    kg, st = world
    # CS201 (4) + MA201 (3) in semester 3 is over Riya's 6-credit headroom; no mutex pair involved
    r, _ = _macro(st, kg, requests=[macro.Request("CS201", 3), macro.Request("MA201", 3)])
    assert r.status == "INFEASIBLE_RELAXED"
    assert "CREDIT_CAP_S3" in r.mus and not any(m.startswith("MUTEX") for m in r.mus)


def test_rejected_course_is_swapped(world):
    kg, st = world
    p = st.profile("riya")
    p.locked_out_nodes = {"MA204"}
    st.update_profile(p)
    r, p = _macro(st, kg)
    planned = {c for cs in r.semesters.values() for c in cs}
    assert "MA204" not in planned and r.excluded["MA204"] == "REJECTED_BY_STUDENT"
    assert verify_plan({"semesters": r.semesters}, p, kg, st.states("riya"), macro.DEFAULT_RULES) == []


def test_macro_is_deterministic(world):
    kg, st = world
    a, _ = _macro(st, kg, student="kabir")
    b, _ = _macro(st, kg, student="kabir")
    assert a == b


# ---- verifier ----


def test_verifier_catches_each_break(world):
    kg, st = world
    p = st.profile("riya")
    S = st.states("riya")
    R = macro.DEFAULT_RULES
    cases = {
        "unknown course": {"3": ["XX999"]},
        "not offered": {"4": ["CS201"]},
        "needs CGPA": {"4": ["CS302"]},
        "already completed": {"3": ["CS101"]},
        "over the cap": {"3": ["CS201", "MA204"]},
        "cannot be taken in the same semester": {"5": ["CS201", "MA204"]},
        "needs MA201 first": {"4": ["ST202"]},
    }
    for expect, sems in cases.items():
        v = verify_plan({"semesters": sems}, p, kg, S, R)
        assert any(expect in x for x in v), (expect, v)
    w = {
        "blocks": [
            {
                "micro": "micro_recursion",
                "reason": "GOAL_PATH",
                "items": [{"id": "oer_recursion_video", "activity": "short_video", "minutes": 600, "passive": True}],
            }
        ]
    }
    v = verify_plan({"week": w}, p, kg, S, R)
    assert any("budget" in x for x in v) and any("active practice" in x for x in v)


def test_verifier_imports_no_solver():
    tree = ast.parse((HERE / "verify.py").read_text())
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any(x and ("ortools" in x or "macro" in x or "micro" in x) for x in names), names


def test_week_never_teaches_a_topic_before_its_prerequisite(world):
    # regression: RA4KT skipped a weak prerequisite that the goal path then scheduled later the same week
    kg, st = world
    p = st.profile("kabir")
    S = st.states("kabir")
    w = micro.build_week(p, kg.goals[p.goal_id], kg, S, {"micro_probability": ["micro_probability"]})
    order = [b["micro"] for b in w["blocks"]]
    assert order.index("micro_sets_logic") < order.index("micro_probability")
    assert verify_plan({"week": w}, p, kg, S, macro.DEFAULT_RULES) == []
