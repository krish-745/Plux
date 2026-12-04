"""Real team data through the prototype: the adapter, the half-credit fix and the faster prerequisite order.

Tests that need pulled data skip when it is absent (experiments/kg/pull.sh, experiments/prototype_1_3/pull_students.sh).
"""

from __future__ import annotations

import copy
from pathlib import Path

import networkx as nx
import pytest

from experiments.prototype_1_3 import realdata as R
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import Calibration


def _real_world():
    kglib = pytest.importorskip("experiments.kg.kglib", reason="experiments/kg not present")
    if not (kglib.BASE / "SOURCE.json").exists():
        pytest.skip("run experiments/kg/pull.sh")
    if not (R.STUDENTS_DIR / "SOURCE.json").exists():
        pytest.skip("run experiments/prototype_1_3/pull_students.sh")
    from experiments.prototype_1_3.real_run import make_world

    return make_world()


def test_prereqs_equals_the_old_full_sort():
    kg = KnowledgeGraph(mock_seed()[0])
    order = list(nx.lexicographical_topological_sort(kg.G_kc))
    for m in kg.micro:
        anc = nx.ancestors(kg.G_kc, m)
        assert kg.prereqs(m) == [n for n in order if n in anc]


def test_half_credits_plan_and_verify():
    seed, students = mock_seed()
    seed = copy.deepcopy(seed)
    for c in seed["courses"]:
        c["credits"] = c["credits"] + 0.5  # 4.5, 3.5: the real catalogue has these
    kg = KnowledgeGraph(seed)
    st = Store(kg, Calibration())
    st.reset_all(students)
    out = Buddy(st).initial_plan("riya")  # raises PlanInvalid if the verifier disagrees with the solver
    assert out["version"] == 1


def test_profile_dict_maps_the_visible_fields():
    kg = KnowledgeGraph(mock_seed()[0])
    p = {
        "id": "X1",
        "programme": {"name": "B.Tech Test"},
        "year": 2,
        "semester": 3,
        "cgpa": {"value": None},
        "goal": {"type": "civil_services", "journey": None},
        "courses_completed": [
            {"code": "CS101", "grade_point": 8.0},
            {"code": "CS999", "grade_point": 9.0},  # not in the catalogue: dropped
            {"code": "MA201", "grade_point": None},  # said, not shown: a bare pass
        ],
        "skill_claims": [{"card": "arrays", "level": "intermediate"}],
        "constraints": {
            "open_elective_slots_left": {"value": 2},
            "credit_headroom_next_sem": {"value": 6},
            "hours_per_week": {"value": 5},
        },
    }
    d = R.profile_dict(p, kg, {"arrays": ["micro_arrays", "micro_pointers"]})
    assert d["completed_courses"] == {"CS101": 0.8, "MA201": R.UNKNOWN_GRADE}
    assert d["self_declared_skills"] == {"micro_arrays": 0.55, "micro_pointers": 0.55}
    assert d["goal_id"] == "GOAL_CIVIL_SERVICES"
    assert d["cgpa"] == 0.0  # not disclosed
    assert d["weekly_hours_available"] == 5.0


def test_leaf_truth_is_deterministic_and_follows_the_card():
    h = {"id": "X1", "mastery": {"arrays": 0.9}, "general_ability": 0.3}
    c2l = {"arrays": ["a"]}
    t1 = R.leaf_truth(h, c2l, ["a", "b"], seed=1)
    assert t1 == R.leaf_truth(h, c2l, ["a", "b"], seed=1)
    assert t1["a"] > 0.6 > t1["b"]  # a card leaf near 0.9, any other near the general ability


def test_student_loader_includes_cohort150_but_never_heldout(tmp_path):
    root = Path(__file__).resolve().parents[3] / "evals" / "students"
    ids = R.student_ids(root)

    # The current visible fixture set is 63 legacy + 69 cohort150 profiles.
    assert len(ids) == 132
    legacy_ids = {p.stem for folder in (root / "profiles", root / "named") for p in folder.glob("*.yaml")}
    cohort_ids = {
        p.stem
        for folder in (root / "cohort150" / "profiles", root / "cohort150" / "named")
        for p in folder.glob("*.yaml")
    }
    assert legacy_ids.isdisjoint(cohort_ids)
    assert {"C001", "N04", "T01"} <= set(ids)
    assert len(ids) == len(set(ids))

    profile, hidden = R.read_student("C001", root)
    assert profile["id"] == hidden["id"] == "C001"
    from prototype.api.engine import _read_profile

    assert _read_profile(root, "C001") == profile
    for sid in ids:
        assert _read_profile(root, sid)["id"] == sid

    for sid in ("S026", "S028", "N01"):
        old_profile, old_hidden = R.read_student(sid, root)
        sub = "named" if sid.startswith("N") else "profiles"
        assert old_profile == R.load_yaml(root / sub / f"{sid}.yaml")
        assert old_hidden == R.load_yaml(root / "hidden" / f"{sid}.yaml")

    # A held-out file may exist on disk, but is not part of the public profile roots.
    sandbox_root = tmp_path
    (sandbox_root / "profiles").mkdir()
    (sandbox_root / "named").mkdir()
    (sandbox_root / "hidden").mkdir()
    heldout = sandbox_root / ".heldout"
    heldout.mkdir(exist_ok=True)
    (heldout / "X.yaml").write_text("id: X\n", encoding="utf-8")
    assert "X" not in R.student_ids(sandbox_root)
    with pytest.raises((FileNotFoundError, ValueError)):
        R.read_student("../.heldout/X", sandbox_root)


def test_unmapped_and_undecided_cohort_goals_are_preserved_without_fallback():
    root = Path(__file__).resolve().parents[3] / "evals" / "students"
    kg = KnowledgeGraph(mock_seed()[0])
    expected_raw = {
        "C026": None,  # explicitly undecided
        "N06": None,
        "C039": None,  # YAML null
        "S1025": "data_analytics",
        "C037": "robotics_hardware",
        "C038": "medical_pg",
    }
    for sid, raw_goal in expected_raw.items():
        visible, _ = R.read_student(sid, root)
        profile = R.profile_dict(visible, kg, {})
        assert profile["goal_id"] == ""
        assert profile["declared_goal_raw"] == raw_goal


def test_real_seed_is_valid_and_every_goal_exists():
    kg, c2l = _real_world()
    assert kg.validate() == []
    assert len(kg.micro) > 1000 and len(kg.courses) >= 61  # 61 on graph 6047260, 129 on 1d32a5d (IDE, HSS, projects)
    assert {"GOAL_SDE", "GOAL_CIVIL_SERVICES"} <= set(kg.goals)
    assert kg.goals["GOAL_SDE"].targets  # the card map reaches the graph
    assert not kg.goals["GOAL_CIVIL_SERVICES"].targets  # a goal the product doesn't support has no topic map
    assert any(c.credits % 1 for c in kg.courses.values())  # half credits are really in the data


def test_every_real_student_gets_a_verified_plan():
    kg, c2l = _real_world()
    ids = R.student_ids()
    assert len(ids) == 63
    profs = [R.profile_dict(R.read_student(s)[0], kg, c2l) for s in ids]
    st = Store(kg, Calibration())
    st.reset_all(profs)
    b = Buddy(st)
    for p in profs:
        b.initial_plan(p["student_id"])  # PlanInvalid fails the test
    assert all(st.latest_plan(p["student_id"]) for p in profs)
    # the elective cap must bind on real data: no student is planned more electives than slots (S025 had 0 slots)
    for p in profs:
        plan = st.latest_plan(p["student_id"])[1]
        planned = [c for v in plan["semesters"].values() for c in v]
        own = set(plan.get("programme", {}).get("required", [])) | {c for c in planned if kg.courses[c].elective_slot and plan.get("programme")}
        electives = sum(1 for c in planned if kg.courses[c].course_type == "Open_Elective" and c not in own)
        assert electives <= p["remaining_open_electives"], p["student_id"]


def test_closed_loop_runs_clean_for_one_student():
    from experiments.prototype_1_3.real_run import run_student, score

    kg, c2l = _real_world()
    p, h = R.read_student("N01")
    prof = R.profile_dict(p, kg, c2l)
    truth = R.leaf_truth(h, c2l, sorted(kg.micro), 0)
    st = Store(kg, Calibration())
    st.reset_all([prof])
    log = run_student(Buddy(st), "N01", truth, weeks=2, seed=0)
    s = score(log)
    assert s["invalid_plans"] == 0 and s["events"] > 0
    assert s["mae_after"] < s["mae_prior_on_same_leaves"]  # the evidence moved belief toward the truth


def test_every_de_course_has_a_slot_and_slots_hold_one_course_each():
    kg, _ = _real_world()
    slots = {}
    for c in kg.courses.values():
        if c.elective_slot:
            slots.setdefault(c.elective_slot, []).append(c.code)
    de = {k: v for k, v in slots.items() if k.startswith("DE-")}
    assert sorted(de) == ["DE-I", "DE-II", "DE-III", "DE-IV", "DE-V", "DE-VI"]
    assert sum(len(v) for v in de.values()) == 33
    assert {"HSS-I", "HSS-II", "IDE-I", "IDE-II", "IDE-III"} <= set(slots)  # graph 1d32a5d adds these
    assert slots["DE-I"] and all(kg.courses[c].semester == 6 for c in slots["DE-I"])


def test_verifier_rejects_two_courses_from_one_de_slot_and_planner_never_makes_one():
    kg, c2l = _real_world()
    ids = R.student_ids()
    profs = [R.profile_dict(R.read_student(s)[0], kg, c2l) for s in ids]
    st = Store(kg, Calibration())
    st.reset_all(profs)
    b = Buddy(st)
    for p in profs:
        b.initial_plan(p["student_id"])
        planned = [c for v in st.latest_plan(p["student_id"])[1]["semesters"].values() for c in v]
        slots = [kg.courses[c].elective_slot for c in planned if kg.courses[c].elective_slot]
        assert len(slots) == len(set(slots)), p["student_id"]
    # hand-made violation: two DE-I courses in semester 6
    from experiments.prototype_1_3.schemas import StudentProfile
    from experiments.prototype_1_3.verify import verify_plan

    prof = StudentProfile(**{**profs[0], "current_semester": 6, "last_semester": 8, "completed_courses": {}})
    plan = {"semesters": {"6": ["CSX29", "CSX30"]}}
    out = verify_plan(plan, prof, kg, {}, {})
    assert any("DE-I allows one course" in x for x in out), out


def test_full_run_writes_every_version_and_the_reports(tmp_path):
    _real_world()  # skips when the graph or students are not pulled
    import sqlite3

    from experiments.prototype_1_3 import full_run

    full_run.main(["--students", "N01", "--weeks", "2", "--all-branches", "--out", str(tmp_path)])
    for name in ("N01_semester_plan.md", "N01_weekly_plans.md", "N01_versions.md", "N01_plans.sqlite", "summary.md"):
        assert (tmp_path / name).exists(), name
    n = sqlite3.connect(tmp_path / "N01_plans.sqlite").execute("select count(*) from plan_versions").fetchone()[0]
    rows = [x for x in (tmp_path / "N01_versions.md").read_text().splitlines() if x.startswith("| ") and x[2].isdigit()]
    assert len(rows) == n > 2  # one row per saved version, including the two commands
    assert "T5_STUDENT_OVERRIDE" in "".join(rows) and "T6_GOAL_SWITCH" in "".join(rows)
    # week 2 shows the plan after week 1's answers, not the one after the commands that end the run
    import re

    weeks = re.findall(r"^## Week (\d) \(plan v(\d+)\)", (tmp_path / "N01_weekly_plans.md").read_text(), re.M)
    assert [int(w) for w, _ in weeks] == [1, 2] and 1 == int(weeks[0][1]) < int(weeks[1][1]) < n - 1
    # the two commands re-solve the semester plan, so the report lists them
    assert "T5_STUDENT_OVERRIDE" in (tmp_path / "N01_semester_plan.md").read_text()


def test_courses_run_only_in_their_programme_semester():
    """A semester 3 course cannot swap with a semester 5 one because both are odd. A backlog (programme semester
    already passed) may be retaken in a later semester of the same parity."""
    kg, c2l = _real_world()
    profs = [R.profile_dict(R.read_student(s)[0], kg, c2l) for s in R.student_ids()]
    st = Store(kg, Calibration())
    st.reset_all(profs)
    b = Buddy(st)
    backlog = 0
    for p in profs:
        b.initial_plan(p["student_id"])
        for s, cs in st.latest_plan(p["student_id"])[1]["semesters"].items():
            for c in cs:
                prog = kg.courses[c].semester
                if prog >= p["current_semester"]:
                    assert int(s) == prog, (p["student_id"], c, s, prog)
                else:
                    backlog += 1
                    assert int(s) >= p["current_semester"] and (int(s) - prog) % 2 == 0, (p["student_id"], c, s)
    from experiments.prototype_1_3.schemas import StudentProfile
    from experiments.prototype_1_3.verify import verify_plan

    prof = StudentProfile(**{**profs[0], "current_semester": 3, "last_semester": 8, "completed_courses": {}})
    out = verify_plan({"semesters": {"5": ["CSX09"]}}, prof, kg, {}, {})  # CSX09 is a semester 3 course
    assert any("CSX09 is not offered in semester 5" in x for x in out), out


def test_cse_plans_hold_every_compulsory_course_and_one_course_per_slot():
    """A CSE student's plan has every compulsory course still ahead in its own semester, and exactly one course in
    every elective slot still ahead. A gap is allowed only when the plan names it with a reason."""
    kg, c2l = _real_world()
    profs = [R.profile_dict(R.read_student(s)[0], kg, c2l) for s in R.student_ids()]
    st = Store(kg, Calibration())
    st.reset_all(profs)
    b = Buddy(st)
    gaps, cse = {}, 0
    for p in profs:
        sid = p["student_id"]
        b.initial_plan(sid)
        plan = st.latest_plan(sid)[1]
        prog = plan.get("programme", {})
        if not kg.follows_programme(p["programme"]):
            assert prog == {}, sid  # the rules are the CSE programme's, not another branch's
            continue
        cse += 1
        where = {c: int(s) for s, cs in plan["semesters"].items() for c in cs}
        for c in prog["required"]:
            assert where.get(c) == kg.courses[c].semester or c in prog["not_placed"], (sid, c)
        for slot, opts in kg.slots().items():
            if slot in prog["slots"]:
                picked = [o for o in opts if o in where]
                assert picked == [prog["slots"][slot]["course"]], (sid, slot, picked)
        if prog["not_placed"]:
            gaps[sid] = prog["not_placed"]
    assert cse == 25
    # N02 has no completed course at all and S020 has 32 compulsory courses missing: both are blocked by 8.4(a)
    assert set(gaps) == {"N02", "S020"}, gaps
    assert all(why.startswith(("needs", "could not be fitted")) for g in gaps.values() for why in g.values())


def test_verifier_requires_compulsory_courses_and_filled_slots_and_compulsory_cannot_be_rejected():
    kg, c2l = _real_world()
    p = R.profile_dict(R.read_student("S028")[0], kg, c2l)
    st = Store(kg, Calibration())
    st.reset_all([p])
    b = Buddy(st)
    b.initial_plan("S028")
    plan = st.latest_plan("S028")[1]
    from experiments.prototype_1_3.verify import verify_plan

    prof = st.profile("S028")
    assert verify_plan(plan, prof, kg, st.planning_states("S028"), {}) == []
    broken = copy.deepcopy(plan)
    broken["semesters"]["3"] = [c for c in broken["semesters"]["3"] if c not in ("CSX07", "HSX03")]
    out = verify_plan(broken, prof, kg, st.planning_states("S028"), {})
    assert any("compulsory CSX07" in x for x in out) and any("slot HSS-I" in x for x in out), out
    with pytest.raises(ValueError, match="compulsory"):
        b.reject_course("S028", "CSX07")
    # rejecting a slot option swaps in another option from the same slot
    pick = plan["programme"]["slots"]["DE-I"]["course"]
    b.reject_course("S028", pick)
    new = st.latest_plan("S028")[1]["programme"]["slots"]["DE-I"]["course"]
    assert new != pick and kg.courses[new].elective_slot == "DE-I"



def test_no_path_removes_a_compulsory_course():
    """The guard lives in the planner and the verifier, not only in the reject command."""
    kg, c2l = _real_world()
    p = R.profile_dict(R.read_student("S028")[0], kg, c2l)
    st = Store(kg, Calibration())
    st.reset_all([p])
    b = Buddy(st)
    b.initial_plan("S028")
    from experiments.prototype_1_3.verify import verify_plan

    backlog = st.latest_plan("S028")[1]["programme"]["backlog_cores"]
    assert backlog, "S028 is expected to have a backlog compulsory course"
    with pytest.raises(ValueError, match="backlog"):
        b.reject_course("S028", backlog[0])
    # a rejection written straight into the profile (an admin edit, an import) does not drop a compulsory course
    prof = st.profile("S028")
    prof.locked_out_nodes = set(prof.locked_out_nodes) | {"CSX20"}
    st.update_profile(prof)
    b.change_goal("S028", "GOAL_AI")
    plan = st.latest_plan("S028")[1]
    assert any("CSX20" in cs for cs in plan["semesters"].values())
    assert "CSX20" not in plan["programme"]["not_placed"]
    assert verify_plan(plan, st.profile("S028"), kg, st.planning_states("S028"), {}) == []
    # and a plan that drops it with the reason "rejected" is refused by the verifier
    broken = copy.deepcopy(plan)
    broken["semesters"] = {s: [c for c in cs if c != "CSX20"] for s, cs in broken["semesters"].items()}
    broken["programme"]["not_placed"]["CSX20"] = "REJECTED_BY_STUDENT"
    out = verify_plan(broken, st.profile("S028"), kg, st.planning_states("S028"), {})
    assert any("compulsory CSX20 cannot be dropped" in x for x in out), out

def _first_week(sid):
    kg, c2l = _real_world()
    p = R.profile_dict(R.read_student(sid)[0], kg, c2l)
    st = Store(kg, Calibration())
    st.reset_all([p])
    Buddy(st).initial_plan(sid)
    plan = st.latest_plan(sid)[1]
    return kg, p, plan, plan["week"]


def test_the_week_puts_the_current_semesters_courses_first_and_keeps_time_for_the_goal():
    kg, p, plan, wk = _first_week("S028")  # CSE, semester 3, software engineer
    current = set(plan["semesters"][str(p["current_semester"])])
    mins = lambda b: sum(i["minutes"] for i in b["items"])  # noqa: E731
    course = [b for b in wk["blocks"] if b.get("course")]
    goal = [b for b in wk["blocks"] if not b.get("course")]
    assert all(b["course"] in current for b in course)
    academic, total = sum(mins(b) for b in course), wk["minutes"]
    assert 0.5 <= academic / total <= 0.7, (academic, total)  # about the 60% share, the goal gets the rest
    assert goal and any(b["reason"] == "GOAL_PATH" for b in goal)
    # every current course that has material gets time this week
    with_material = {c for c in current if any(kg.resources_for(t) for t in kg.courses[c].teaches)}
    assert {b["course"] for b in course} >= with_material - {"CSX14"}  # CSX14's topics are behind checks this week
    # an earlier topic is there only as a prerequisite of a current course's topic
    for b in course:
        t = b["micro"]
        assert t in kg.courses[b["course"]].teaches or any(
            t in kg.prereqs(x) for x in kg.courses[b["course"]].teaches if x in kg.micro
        ), t


def test_a_goal_with_no_topic_map_still_gets_a_week_of_its_courses():
    kg, p, plan, wk = _first_week("S013")  # designer: no skills mapped to the goal
    assert wk["blocks"] and all(b.get("course") for b in wk["blocks"])


def test_repairs_do_not_crowd_the_current_courses_out_after_week_one():
    from experiments.prototype_1_3.real_run import run_student

    kg, c2l = _real_world()
    p, h = R.read_student("S028")
    prof = R.profile_dict(p, kg, c2l)
    truth = R.leaf_truth(h, c2l, sorted(kg.micro), 0)
    st = Store(kg, Calibration())
    st.reset_all([prof])
    run_student(Buddy(st), "S028", truth, weeks=1, seed=0)
    wk = st.latest_plan("S028")[1]["week"]
    mins = lambda b: sum(i["minutes"] for i in b["items"])  # noqa: E731
    course = sum(mins(b) for b in wk["blocks"] if b.get("course"))
    assert any(b["reason"].startswith("REMEDIATE") for b in wk["blocks"])  # repairs exist by now ...
    assert course / wk["minutes"] >= 0.5  # ... and the current courses still get their share
    assert len({b["course"] for b in wk["blocks"] if b.get("course")}) >= 3


def test_question_minutes_come_from_marks_or_the_format_median():
    assert R.question_minutes({"marks": 10, "format": "long"}, {"long": 6}) == (18, "marks")  # 10 x 1.8
    assert R.question_minutes({"marks": None, "format": "mcq"}, {"mcq": 2}) == (4, "format median")  # 2 x 1.8
    assert R.question_minutes({"marks": 0.5, "format": "mcq"}, {}) == (R.MIN_QUESTION_MINUTES, "marks")


def test_a_check_asks_separate_quick_questions_answered_in_one_week():
    from experiments.prototype_1_3.real_run import run_student

    kg, c2l = _real_world()
    p, h = R.read_student("S028")
    prof = R.profile_dict(p, kg, c2l)
    st = Store(kg, Calibration())
    st.reset_all([prof])
    b = Buddy(st)
    b.initial_plan("S028")
    checks = [x for x in st.latest_plan("S028")[1]["week"]["blocks"] if x["reason"] == "BRIDGE_VERIFY"]
    assert checks
    for c in checks:
        ids = [i["id"] for i in c["items"]]
        assert len(ids) == len(set(ids)) <= c["checks_left"]  # separate questions, no more than the checks left
        quick = [r for r in kg.resources_for(c["micro"]) if r.activity == "quiz_item" and r.format in ("mcq", "msq", "short")]
        if quick:
            assert all(i["format"] in ("mcq", "msq", "short") for i in c["items"]), c["micro"]
        assert all(i["time_basis"] in ("marks", "format median") for i in c["items"])
    three = next(c for c in checks if len(c["items"]) == 3)
    truth = R.leaf_truth(h, c2l, sorted(kg.micro), 0)
    st.reset_all([prof])
    run_student(Buddy(st), "S028", truth, weeks=1, seed=0)
    assert st.states("S028")[three["micro"]].assessments_taken >= 3  # all three checks in the first week


def test_external_material_loads_and_lessons_recommend_resources_that_cover_the_topic():
    kg, _ = _real_world()
    assert len(kg.ext_skills) >= 400 and sum(len(v) for v in kg.learning.values()) > 5000
    assert set(kg.ext_goal_targets) == {"GOAL_SDE", "GOAL_AI"}
    got = kg.learn_from("recursion_base_and_recursive_case")
    assert [r.role for r in got] == ["teach", "video", "practice"] and all(r.url.startswith("http") for r in got)
    # a student who prefers video is shown the video first
    assert kg.learn_from("recursion_base_and_recursive_case", ["short_video"])[0].role == "video"
    # a resource has no minutes and is never an item in the week
    assert not hasattr(got[0], "minutes")


def test_a_week_recommends_resources_and_a_self_study_list_without_changing_its_minutes():
    kg, p, plan, wk = _first_week("S028")
    lessons = [b for b in wk["blocks"] if b["reason"] != "BRIDGE_VERIFY"]
    assert any(b.get("recommended") for b in lessons)
    for b in wk["blocks"]:
        for r in b.get("recommended", []):
            assert r["id"] in {x.id for x in kg.learning[b["micro"]]} and r["url"]
        assert all("url" not in i for i in b["items"])  # recommendations are not week items
    ss = wk["self_study"]
    assert 0 < len(ss) <= 5 and all(s["skill"] in kg.ext_skills and s["resources"] for s in ss)
    assert wk["minutes"] <= wk["budget_minutes"]  # unchanged: the recommendations take no budget


def test_registered_semester_is_locked_until_it_ends():
    """The first plan registers the current semester. A goal change, a swap request or a rejection later in the
    semester never changes it; later semesters (the next IDE or DE) may still change for the goal."""
    from experiments.prototype_1_3 import macro as M
    from experiments.prototype_1_3.verify import verify_plan

    kg, c2l = _real_world()
    p = R.profile_dict(R.read_student("S013")[0], kg, c2l)
    st = Store(kg, Calibration())
    st.reset_all([p])
    b = Buddy(st)
    b.initial_plan("S013")
    cur = str(p["current_semester"])
    reg = st.latest_plan("S013")[1]["semesters"][cur]
    assert sorted(st.profile("S013").registered_courses) == sorted(reg) and reg
    b.change_goal("S013", next(g for g in kg.goals if g != p["goal_id"]))
    assert st.latest_plan("S013")[1]["semesters"][cur] == reg
    ide = next(c for c in reg if (kg.courses[c].elective_slot or "").startswith("IDE"))
    other = next(c for c, k in kg.courses.items() if k.elective_slot == kg.courses[ide].elective_slot and c != ide)
    b.request_placement("S013", [M.Request(course=other, semester=int(cur))])
    assert st.latest_plan("S013")[1]["semesters"][cur] == reg
    with pytest.raises(ValueError, match="registered"):
        b.reject_course("S013", ide)
    broken = copy.deepcopy(st.latest_plan("S013")[1])
    broken["semesters"][cur] = [c for c in reg if c != ide] + [other]
    out = verify_plan(broken, st.profile("S013"), kg, st.planning_states("S013"), {})
    assert any("after registration" in x for x in out) and any("mid-semester" in x for x in out), out


def test_ide_never_comes_from_the_students_own_department():
    from experiments.prototype_1_3.verify import _dept, _ide_violations

    kg, _ = _real_world()
    own = {_dept(c.code) for c in kg.courses.values() if (c.elective_slot or "").startswith("DE-")}
    ides = [c for c, k in kg.courses.items() if (k.elective_slot or "").startswith("IDE")]
    assert ides and not any(_dept(c) in own for c in ides)  # the programme file holds no own-branch IDE
    de = next(c for c, k in kg.courses.items() if (k.elective_slot or "").startswith("DE-"))
    import dataclasses

    kg.courses[de] = dataclasses.replace(kg.courses[de], elective_slot="IDE-I")
    assert _ide_violations({6: [de]}, kg)
