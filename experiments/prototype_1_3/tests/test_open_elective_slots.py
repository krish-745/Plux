"""Adobe case 2: the open elective slots a student has left decide how many of the programme's open (IDE-) slots the
planner fills; the rest are reported, not silently kept or dropped."""

import pytest

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.verify import verify_plan

PROGRAMME = "B.Tech Mechanical Engineering"


def _world(left: int, registered=()):
    def course(code, term, kind="Core", slot=None):
        return dict(code=code, title=code, credits=3, semester=term, semester_offered="Both", course_type=kind,
                    elective_slot=slot, teaches={})

    catalogue = [course("ME3001", 3), course("ME4001", 4), course("ME5001", 5),
                 course("OE4001", 4, "Open_Elective", "IDE-I"), course("OE4002", 4, "Open_Elective", "IDE-I"),
                 course("OE5001", 5, "Open_Elective", "IDE-II"), course("OE7001", 7, "Open_Elective", "IDE-III"),
                 course("HS3001", 3, "Open_Elective", "HSS-I"), course("OE3001", 3, "Open_Elective")]
    seed = dict(programme=PROGRAMME, courses=catalogue, micro=[], resources=[], milestones=[], mutex=[],
                goals=[dict(id="goal", name="Goal", targets={}, weights={}, milestones=[], courses=[])])
    kg = KnowledgeGraph(seed)
    profile = StudentProfile(student_id="s", programme=PROGRAMME, year=2, current_semester=3, goal_id="goal",
                             cgpa=7.4, cgpa_known=True, remaining_open_electives=left,
                             registered_courses=list(registered))
    store = Store(kg, Calibration())
    store.add_student(profile)
    return kg, profile, store.states("s")


@pytest.mark.parametrize("left,kept,over", [(3, {"IDE-I", "IDE-II", "IDE-III"}, set()),
                                            (2, {"IDE-I", "IDE-II"}, {"IDE-III"}),
                                            (0, set(), {"IDE-I", "IDE-II", "IDE-III"})])
def test_open_slots_left_cap_the_programme_open_slots(left, kept, over):
    kg, profile, states = _world(left)
    res = macro.solve_macro(profile, kg.goals["goal"], kg, states)
    placed = {c for cs in res.semesters.values() for c in cs}
    assert {"ME3001", "ME4001", "ME5001", "HS3001"} <= placed  # cores and the HSS slot never count
    assert set(res.programme["slots"]) - {"HSS-I"} == kept
    assert {s for s, why in res.programme["not_placed"].items() if why.startswith(macro.OPEN_SLOTS_USED)} == over
    assert sum(1 for c in placed if c.startswith("OE")) == len(kept)
    plan = {"semesters": {str(s): cs for s, cs in res.semesters.items()}, "programme": res.programme}
    assert verify_plan(plan, profile, kg, states, {}) == []


def test_verifier_refuses_more_open_electives_than_slots_left():
    kg, profile, states = _world(2)
    res = macro.solve_macro(profile, kg.goals["goal"], kg, states)
    forged = {str(s): list(cs) for s, cs in res.semesters.items()}
    forged["7"] = [*forged.get("7", []), "OE7001"]
    v = verify_plan({"semesters": forged, "programme": res.programme}, profile, kg, states, {})
    assert any("3 open electives, only 2 slots" in x for x in v)


def test_an_open_elective_registered_this_semester_does_not_use_a_slot_left():
    kg, profile, states = _world(0, registered=("ME3001", "HS3001", "OE3001"))
    res = macro.solve_macro(profile, kg.goals["goal"], kg, states)  # feasible: the registration is already taken
    assert "OE3001" in res.semesters[3] and not any(c.startswith("OE") for s in (4, 5, 7) for c in res.semesters[s])
    plan = {"semesters": {str(s): cs for s, cs in res.semesters.items()}, "programme": res.programme}
    assert verify_plan(plan, profile, kg, states, {}) == []


def test_an_assumed_slot_count_seeds_from_the_programme_open_slots_ahead():
    kg, profile, _ = _world(2)
    assert macro.open_slots_ahead(profile, kg) == 3  # IDE-I, IDE-II, IDE-III; HSS-I is not an open slot
    other = profile.model_copy(update={"programme": "B.Tech Chemical Engineering"})
    assert macro.open_slots_ahead(other, kg) is None  # no curriculum for it: the profile's own number stands
