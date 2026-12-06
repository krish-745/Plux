"""Elective picks read the goal's external targets too."""

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.verify import verify_plan

PROGRAMME = "BS Economics"


def course(code, term, slot=None, teaches=None, kind="Open_Elective"):
    return dict(code=code, title=code, credits=3, semester=term, semester_offered="Both", course_type=kind,
                elective_slot=slot, teaches=teaches or {})


def world(catalogue, *, ext=None, sizes=None, completed=None, sem=6):
    topics = sorted({t for c in catalogue for t in c["teaches"]} | {"pricing"})
    seed = dict(programme=PROGRAMME, courses=catalogue, micro=[{"id": t, "name": t, "domain": "STEM"} for t in topics],
                resources=[], milestones=[], mutex=[],
                goals=[dict(id="quant", name="Quant", targets={}, weights={}, milestones=[], courses=[])],
                ext_skills=[{"id": "x_put_call_parity", "name": "Put-call parity", "area": "Quant", "requires": []},
                            {"id": "x_option_pricing", "name": "Option pricing", "area": "Quant", "requires": ["pricing"]}],
                ext_goal_targets={"quant": ext if ext is not None else {"x_put_call_parity": 1.0, "x_option_pricing": 0.5}})
    if sizes:
        seed["slot_sizes"] = sizes
    kg = KnowledgeGraph(seed)
    profile = StudentProfile(student_id="s", programme=PROGRAMME, year=3, current_semester=sem, goal_id="quant",
                             cgpa=7.9, cgpa_known=True, completed_courses=completed or {})
    store = Store(kg, Calibration())
    store.add_student(profile)
    return kg, profile, store.states("s")


def solve(kg, profile, states):
    res = macro.solve_macro(profile, kg.goals["quant"], kg, states)
    plan = {"semesters": {str(s): cs for s, cs in res.semesters.items()}, "programme": res.programme}
    assert verify_plan(plan, profile, kg, states, {}) == []
    return res


def test_an_external_target_and_its_course_prerequisite_count_as_goal_fit():
    cat = [course("AA701", 7, "IDE-III"), course("ZZ701", 7, "IDE-III", {"put_call_parity": 1.0}),
           course("AA702", 7, "HSS-II"), course("ZZ702", 7, "HSS-II", {"pricing": 1.0})]
    res = solve(*world(cat))
    assert res.programme["slots"]["IDE-III"] == {"course": "ZZ701", "pick": "goal fit"}  # x_put_call_parity's topic
    assert res.programme["slots"]["HSS-II"] == {"course": "ZZ702", "pick": "goal fit"}  # x_option_pricing needs it
    res = solve(*world(cat, ext={}))  # no goal signal: the first option, said so
    assert res.programme["slots"]["IDE-III"] == {"course": "AA701", "pick": "no goal signal: first option"}

