"""Elective picks read the goal's external targets too, and a sized elective group (R049) takes its count."""

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.verify import verify_plan

PROGRAMME = "BS Economics"


def course(code, term, slot=None, teaches=None, kind="Open_Elective"):
    return dict(code=code, title=code, credits=3, semester=term, semester_offered="Both", course_type=kind,
                elective_slot=slot, teaches=teaches or {})


def world(catalogue, *, ext=None, sizes=None, completed=None, sem=6, tracks=None, targets=None):
    topics = sorted({t for c in catalogue for t in c["teaches"]} | {"pricing"})
    seed = dict(programme=PROGRAMME, courses=catalogue, micro=[{"id": t, "name": t, "domain": "STEM"} for t in topics],
                resources=[], milestones=[], mutex=[],
                goals=[dict(id="quant", name="Quant", targets=targets or {}, weights={}, milestones=[], courses=[])],
                ext_skills=[{"id": "x_put_call_parity", "name": "Put-call parity", "area": "Quant", "requires": []},
                            {"id": "x_option_pricing", "name": "Option pricing", "area": "Quant", "requires": ["pricing"]}],
                ext_goal_targets={"quant": ext if ext is not None else {"x_put_call_parity": 1.0, "x_option_pricing": 0.5}})
    if sizes:
        seed["slot_sizes"] = sizes
    if tracks:
        seed["slot_tracks"] = tracks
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


def test_a_sized_group_takes_its_count_across_semesters_and_prefers_goal_courses():
    spec = [course(f"SP7{i}", 7, "Spec") for i in range(3)] + [course(f"SP8{i}", 8, "Spec") for i in range(3)]
    spec[4]["teaches"] = {"put_call_parity": 1.0}
    kg, profile, states = world(spec, sizes={"Spec": 4})
    res = solve(kg, profile, states)
    pick = res.programme["slots"]["Spec"]
    assert len(pick["courses"]) == 4 and "SP81" in pick["courses"] and pick["goal_fit"] == ["SP81"]
    assert pick["pick"] == "goal fit"
    kg, profile, states = world(spec, sizes={"Spec": 4}, completed={"SP70": 8.0, "SP71": 8.0, "SP72": 8.0}, sem=8)
    res = solve(kg, profile, states)  # three done in semester 7: one more in semester 8
    assert len(res.semesters[8]) == 1


def test_the_published_release_sizes_the_economics_specialisation_group():
    from prototype.api import pg_graph

    assert pg_graph.spec_size() == 4  # R049, verified in seed/rules/rule.jsonl


def test_a_group_with_tracks_takes_one_whole_track_the_one_that_serves_the_goal():
    spec = [course(f"TH7{i}", 7, "Spec") for i in range(3)] + [course("TH80", 8, "Spec")]
    spec += [course(f"FN7{i}", 7, "Spec") for i in range(2)] + [course(f"FN8{i}", 8, "Spec") for i in range(2)]
    spec[-1]["teaches"] = {"put_call_parity": 1.0}
    tracks = {"Spec": {"Economic Theories": ["TH70", "TH71", "TH72", "TH80"],
                       "Finance & Risk Management": ["FN70", "FN71", "FN80", "FN81"]}}
    kg, profile, states = world(spec, sizes={"Spec": 4}, tracks=tracks)
    res = solve(kg, profile, states)
    pick = res.programme["slots"]["Spec"]
    assert sorted(pick["courses"]) == ["FN70", "FN71", "FN80", "FN81"] and pick["track"] == "Finance & Risk Management"
    assert pick["pick"] == "goal fit: the Finance & Risk Management track serves Quant"
    mixed = {"semesters": {"7": ["TH70", "TH71", "FN70"], "8": ["FN81"]}, "programme": res.programme}
    assert any("mixes tracks" in v for v in verify_plan(mixed, profile, kg, states, {}))


def test_summer_courses_add_no_term_contact_hours():
    import os

    import psycopg
    import pytest
    from psycopg.rows import dict_row

    try:
        conn = psycopg.connect(os.environ.get("DATABASE_URL", ""), row_factory=dict_row, connect_timeout=3)
    except Exception:
        pytest.skip("no Postgres with the kg tables")
    from prototype.api import pg_graph

    with conn:
        kg, _ = pg_graph.make_world("cse", conn=conn)
    for code in ("CSX65", "MEX59", "HSX65"):  # the summer internships of each programme
        if code in kg.courses:
            assert kg.courses[code].weekly_workload_hrs == 0.0, code
    assert sum(len(cs) for cs in kg.slot_tracks.get("Spec", {}).values()) >= 4


def test_an_extra_goal_course_never_pushes_the_student_out_of_the_goal_track():
    spec = [course(f"TH8{i}", 8, "Spec") for i in range(4)]
    spec += [course(f"FN7{i}", 7, "Spec") for i in range(2)] + [course(f"FN8{i}", 8, "Spec") for i in range(2)]
    spec[-1]["teaches"] = {"put_call_parity": 1.0}
    extra = {**course("EX701", 7, teaches={"put_call_parity": 1.0, "pricing": 1.0}), "weekly_workload_hrs": 18.0}
    tracks = {"Spec": {"Economic Theories": [f"TH8{i}" for i in range(4)],
                       "Finance & Risk Management": ["FN70", "FN71", "FN80", "FN81"]}}
    kg, profile, states = world([*spec, extra], sizes={"Spec": 4}, tracks=tracks, targets={"pricing": 0.9})
    # 24 contact hours a semester: the extra course and two Finance courses can't share semester 7
    res = macro.solve_macro(profile, kg.goals["quant"], kg, states, rules={"max_contact_hours_per_sem": 24})
    assert res.programme["slots"]["Spec"]["track"] == "Finance & Risk Management"
    assert "EX701" not in res.semesters[7]
