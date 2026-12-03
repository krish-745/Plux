"""T043 on this engine: the transcript rules are small, pure and config-driven. Offline, no model."""

import ast
from pathlib import Path
from types import SimpleNamespace

from app.planner.transcript_config import CONFIG
from experiments.prototype_1_3 import macro
from experiments.prototype_1_3 import transcript_rules as tr
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.realdata import LEGACY_UNKNOWN_GRADE, UNKNOWN_GRADE
from experiments.prototype_1_3.schemas import Calibration, StudentProfile

KG = SimpleNamespace(courses={"C": SimpleNamespace(prereqs=["A", "B", "D"])})


def prof(**grades) -> SimpleNamespace:
    return SimpleNamespace(completed_courses=grades)


def test_one_weak_prerequisite_adds_time_once() -> None:
    pct, why = tr.lesson_pct("C", KG, prof(A=0.6, B=0.6, D=0.8))
    assert pct == CONFIG.low_boost_pct and len(why) == 2 and "A grade 0.6" in why[0]


def test_strong_prerequisites_cut_time_only_when_none_is_weak() -> None:
    assert tr.lesson_pct("C", KG, prof(A=0.95, B=0.8, D=0.8))[0] == -CONFIG.high_cut_pct
    assert tr.lesson_pct("C", KG, prof(A=0.95, B=0.6, D=0.8))[0] == CONFIG.low_boost_pct  # a weak one wins
    assert tr.lesson_pct("C", KG, prof(A=0.8, B=0.8, D=0.8)) == (0, [])


def test_an_unshown_grade_says_nothing() -> None:
    assert tr.lesson_pct("C", KG, prof(A=UNKNOWN_GRADE, B=0.8)) == (0, [])
    assert tr.lesson_pct("C", KG, prof(A=LEGACY_UNKNOWN_GRADE, B=0.8)) == (0, [])
    assert tr.lesson_pct("nope", KG, prof(A=0.1)) == (0, [])


def test_scaling_keeps_the_items_the_lesson_and_adds_the_reason_but_no_proof() -> None:
    block = {"micro": "m", "reason": "COURSE_PATH", "items": [{"id": "a", "minutes": 10, "passive": True},
                                                              {"id": "b", "minutes": 20, "passive": False}]}
    out = tr.scale_bundle(block, 30, ["A grade 0.6 is below 0.75"])
    assert [i["minutes"] for i in out["items"]] == [13, 26] and [i["id"] for i in out["items"]] == ["a", "b"]
    assert out["time_change"] == {"pct": 30, "because": ["A grade 0.6 is below 0.75"]}
    assert set(out) - set(block) == {"time_change"}  # nothing about proof or mastery is written
    assert tr.scale_bundle(block, 0, []) is block


def test_near_the_floor_caps_extra_credits_and_electives() -> None:
    near = SimpleNamespace(cgpa=CONFIG.cgpa_floor + CONFIG.near_floor_margin - 0.1, cgpa_known=True,
                           remaining_open_electives=9)
    far = SimpleNamespace(cgpa=CONFIG.cgpa_floor + CONFIG.near_floor_margin + 0.1, cgpa_known=True,
                          remaining_open_electives=9)
    unknown = SimpleNamespace(cgpa=0.0, cgpa_known=False, remaining_open_electives=9)
    assert tr.extra_credit_limit(near, 20) == CONFIG.normal_load_credits
    assert tr.extra_credit_limit(near, 3) == 3 and tr.extra_credit_limit(near, None) is None
    assert tr.extra_credit_limit(far, 20) == 20 and tr.extra_credit_limit(unknown, 20) == 20
    assert tr.open_elective_limit(near) == CONFIG.max_electives_near_floor
    assert tr.open_elective_limit(far) == 9 and tr.open_elective_limit(unknown) == 9


def test_the_solver_gives_a_student_near_the_floor_fewer_electives() -> None:
    seed, students = mock_seed()
    kg = KnowledgeGraph(seed)
    st = Store(kg, Calibration())
    st.reset_all(students)
    p = st.profile("meher").model_copy(update={"remaining_open_electives": 6, "next_sem_credit_headroom": 40})

    def electives(cgpa: float) -> int:
        q = p.model_copy(update={"cgpa": cgpa})
        r = macro.solve_macro(q, kg.goals[q.goal_id], kg, st.states("meher"), rules={"max_credits_per_sem": 40})
        assert r.status == "OK"
        return sum(1 for cs in r.semesters.values() for c in cs if kg.courses[c].course_type == "Open_Elective")

    near = electives(CONFIG.cgpa_floor + 0.4)
    assert near <= CONFIG.max_electives_near_floor < electives(8.0)  # the twin really does take more


def test_no_grade_or_credit_constant_in_the_rules_module() -> None:
    path = Path(tr.__file__)
    src = path.read_text(encoding="utf-8")
    bad = [f"{n.lineno}: {n.value}" for n in ast.walk(ast.parse(src))
           if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)
           and n.value not in (0, 1, 50, 100)]  # 100 and 50 are the percent scale and its rounding half
    assert not bad, bad
    assert isinstance(StudentProfile, type)
