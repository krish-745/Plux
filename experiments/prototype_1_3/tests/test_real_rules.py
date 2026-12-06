"""Synthetic T033 release rows exercise the live planner and independent verifier."""

import json
from pathlib import Path

import pytest

from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.macro import Request
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3 import rules
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.verify import verify_plan

FIXTURES = Path(__file__).parent / "fixtures" / "rules"
CSE = "Computer Science and Engineering"
ME = "Mechanical Engineering"


def world(directory=FIXTURES, *, programme=CSE, cgpa=7.5, known=True, completed=None, registered=(), merged=False):
    policies = rules.load_real_rules(directory)

    def course(n, credits, *, term=None, kind="Dept_Elective", mode=None):
        return dict(code=f"CS100{n}", title=f"Course {n}", credits=credits, semester=term,
                    semester_offered="Both", course_type=kind, mode=mode, teaches={})

    catalogue = [
        course(1, 2, term=1, kind="Core"), course(2, 3), course(3, 2), course(4, 2, kind="Minor"),
        course(5, 4, mode="online"), course(6, 2), course(7, 2, mode="online"),
        course(8, 2, mode="online"),
    ]
    seed = dict(programme=CSE, courses=catalogue, micro=[], resources=[], milestones=[], mutex=[],
                goals=[dict(id="goal", name="Goal", targets={}, weights={}, milestones=[],
                            courses=[c["code"] for c in catalogue])])
    if merged:
        seed["course_programmes"] = {c["code"]: ["cse"] for c in catalogue} | {"ME1001": ["me"]}
        seed["programmes_loaded"] = ["cse", "me"]
        seed["courses"].append({**course(1, 2, term=1, kind="Core"), "code": "ME1001"})
    seed["ext_skills"] = [dict(id="outside", name="An open lesson", area="Goal", requires=[])]
    seed["ext_goal_targets"] = {"goal": {"outside": 1.0}}
    seed["learning"] = [dict(id="lesson", skill="outside", role="teach", title="Open lesson",
                             url="https://example.org/lesson", licence="CC-BY", w=1.0, course="Self-study")]
    kg = KnowledgeGraph(seed)
    profile = StudentProfile(student_id="fixture", programme=programme, year=1, cgpa=cgpa, cgpa_known=known,
                             goal_id="goal", last_semester=3, completed_courses=completed or {},
                             registered_courses=list(registered))
    with_states = Store(kg, Calibration())
    with_states.add_student(profile)
    return Buddy(with_states, rules=policies), profile


def initial(buddy, profile):
    states = buddy.store.states(profile.student_id)
    result = buddy.prepare_initial_plan(profile, states)
    assert "plan" in result, result
    assert verify_plan(result["plan"], profile, buddy.kg, states, buddy.rules) == []
    return result["plan"]


def placed(plan):
    return {c for courses in plan["semesters"].values() for c in courses}


def variant(tmp_path, kind, *, remove=False, status=None, verifier="tech-3"):
    rows = [json.loads(line) for line in (FIXTURES / "rule.jsonl").read_text().splitlines()]
    if remove:
        rows = [row for row in rows if row["kind"] != kind]
    else:
        for row in rows:
            if row["kind"] == kind:
                row["verified_by"] = verifier
                if status is not None:
                    row["status"] = status
    (tmp_path / "rule.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    (tmp_path / "minor.jsonl").write_bytes((FIXTURES / "minor.jsonl").read_bytes())
    return tmp_path


@pytest.mark.parametrize("cgpa,known,eligible", [(7.49, True, False), (7.5, True, True), (7.51, True, True),
                                                (10.0, False, False)])
def test_minor_gate_at_stored_precision(cgpa, known, eligible):
    buddy, profile = world(programme=ME, cgpa=cgpa, known=known)
    plan = initial(buddy, profile)
    assert ("CS1004" in placed(plan)) is eligible
    if not eligible:
        reason = plan["excluded"]["CS1004"]
        assert "FX002" in reason and "minimum CPI" in reason and "2026-12-02" in reason
        assert ("CGPA_UNKNOWN" in reason) is (not known)
        assert next(r["needs_cgpa"] for r in plan["coverage"]["limits"] if r["course"] == "CS1004") == 7.5
        forced = {"semesters": {"2": ["CS1004"]}}
        assert any("FX002" in v for v in verify_plan(forced, profile, buddy.kg, {}, buddy.rules))


def test_prerequisite_and_mutex_block_placement_with_source():
    buddy, profile = world()
    plan = initial(buddy, profile)
    assert {"CS1001", "CS1002", "CS1003"} <= placed(plan)
    plan_version = buddy.store.latest_plan(profile.student_id)
    for requests, rule_id, clause in [
        ([Request("CS1002", 1)], "FX004", "3.1"),
        ([Request("CS1002", 2), Request("CS1003", 2)], "FX005", "3.2"),
    ]:
        result = buddy.request_placement(profile.student_id, requests)
        assert result["error"] == "blocked"
        assert rule_id in result["detail"]["blocked_by"]
        assert clause in result["detail"]["rule_text"] and "2026-12-02" in result["detail"]["rule_text"]
        assert buddy.store.latest_plan(profile.student_id) == plan_version
    forced = {"semesters": {"1": ["CS1002", "CS1003"]}}
    violations = verify_plan(forced, profile, buddy.kg, {}, buddy.rules)
    assert any("FX004" in v for v in violations)
    assert any("FX005" in v for v in violations)


def test_row_credit_cap_and_programme_wide_online_cap():
    buddy, profile = world(completed={"CS1007": 0.8})
    plan = initial(buddy, profile)
    assert placed(plan)
    assert all(sum(buddy.kg.courses[c].credits for c in cs) <= 5 for cs in plan["semesters"].values())
    assert {"CS1005", "CS1008"}.isdisjoint(placed(plan))
    forced = {"semesters": {"1": ["CS1001", "CS1005"], "2": ["CS1008"]}}
    violations = verify_plan(forced, profile, buddy.kg, {}, buddy.rules)
    assert any("FX001" in v for v in violations)
    assert any("FX003" in v for v in violations)


@pytest.mark.parametrize("change", ["removed", "null", "draft", "not published"])
def test_incomplete_release_plans_the_verified_part_and_lists_what_is_left(tmp_path, change):
    path = variant(tmp_path, "minor_cgpa", remove=change == "removed",
                   status=change if change in {"draft", "not published"} else None,
                   verifier=None if change == "null" else "tech-3")
    buddy, profile = world(path, programme=ME)
    plan = initial(buddy, profile)
    assert placed(plan) == {"CS1003"}
    missing = next(row for row in plan["academic_rules"]["rules"] if row["kind"] == "minor_cgpa")
    assert missing["state"] == ("not published" if change == "not published" else "unverified")
    assert "not published" in missing["message"]
    assert plan["academic_rules"]["unresolved"]["CS1004"] == plan["excluded"]["CS1004"]
    assert plan["week"]["self_study"][0]["skill"] == "outside"
    blocked = buddy.request_placement(profile.student_id, [Request("CS1004", 2)])
    assert blocked["detail"]["blocked_by"] == "missing_source"
    assert "minor_cgpa" in blocked["detail"]["rule_text"]


def test_only_sourced_permissions_allow_cross_programme_courses():
    buddy, profile = world(programme=ME)
    plan = initial(buddy, profile)
    assert placed(plan) == {"CS1003", "CS1004"}
    for code in ("CS1001", "CS1002", "CS1006"):
        assert code in plan["academic_rules"]["unresolved"]
        assert "unverified" in plan["excluded"][code]
        forged = {"semesters": {"1": [code]}}
        assert any("missing_source" in v for v in verify_plan(forged, profile, buddy.kg, {}, buddy.rules))


def test_missing_files_show_all_kinds_and_keep_the_home_curriculum(tmp_path):
    buddy, profile = world(tmp_path)
    plan = initial(buddy, profile)
    states = {row["kind"]: row["state"] for row in plan["academic_rules"]["rules"]}
    assert states == dict.fromkeys(
        ["credit_max_sem", "minor_cgpa", "online_credit_cap", "prerequisite", "mutex", "open_elective", "minor",
         "contact_hours_max_sem", "elective_specialisation"], "unverified")
    assert "CS1001" in placed(plan)


def test_merged_catalogue_keeps_home_core_and_recovers_only_eligible_foreign_courses(monkeypatch):
    from experiments.prototype_1_3 import macro, micro, orchestrator, verify
    from prototype.api import programmes

    for module, symbol in [(macro, "requirements"), (macro, "solve_macro"), (micro, "build_week"),
                           (orchestrator, "verify_plan"), (verify, "verify_plan")]:
        monkeypatch.setattr(module, symbol, getattr(module, symbol))
    monkeypatch.setattr(programmes, "_installed", False)
    programmes.install()  # the same catalogue adaptation World installs at startup
    buddy, profile = world(programme=ME, merged=True)
    plan = initial(buddy, profile)
    assert placed(plan) == {"ME1001", "CS1003", "CS1004"}
    assert plan["programme"]["required"] == ["ME1001"]
    assert "CS1006" in plan["academic_rules"]["unresolved"]


def test_configured_release_path_is_used(monkeypatch):
    monkeypatch.setenv("FUNDA_RULES_DIR", str(FIXTURES))
    release = rules.load_real_rules()["academic_rules"]
    assert release.scalar("credit_max_sem").row["value"] == 5


def test_recomposing_a_legacy_plan_rechecks_the_semester_projection():
    buddy, profile = world(programme=ME)
    older = Buddy(buddy.store).prepare_initial_plan(profile, buddy.store.states(profile.student_id))["plan"]
    assert {"CS1001", "CS1006"} <= placed(older)

    macro = buddy._kept_macro(profile.student_id, older)
    refreshed = buddy._compose(profile.student_id, macro, {}, {})
    assert placed(refreshed) == {"CS1003", "CS1004"}
    assert verify_plan(refreshed, profile, buddy.kg, {}, buddy.rules) == []


@pytest.mark.parametrize("cgpa,eligible", [(7.4, False), (7.6, True)])
def test_minor_rows_in_real_codes_join_the_graph_through_the_code_map(tmp_path, cgpa, eligible):
    """The release names real course codes and the graph X-codes: a minor joins only through course_code_map.csv."""
    (tmp_path / "rule.jsonl").write_bytes((FIXTURES / "rule.jsonl").read_bytes())
    (tmp_path / "minor.jsonl").write_text((FIXTURES / "minor.jsonl").read_text().replace('"CS1004"', '"CS2104"'))
    buddy, profile = world(tmp_path, programme=ME, cgpa=cgpa)
    assert "missing_source" in initial(buddy, profile)["excluded"]["CS1004"]  # no map: the rule never meets the course
    (tmp_path / "course_code_map.csv").write_text(
        "programme,x_code,real_code,kg_title,title,kg_semester,semester,kg_credits,credits,status,note\n"
        "cs/cse,CS1004,CS2104,Minor course,Minor course,,2,2,2,matched,\n"
        "cs/cse,CS1006,CS2106,Course 6,Course 6,,,2,2,ambiguous,\n")
    buddy, profile = world(tmp_path, programme=ME, cgpa=cgpa)
    plan = initial(buddy, profile)
    assert ("CS1004" in placed(plan)) is eligible
    if not eligible:
        assert plan["excluded"]["CS1004"].startswith("CGPA_BELOW_MIN") and "FX002" in plan["excluded"]["CS1004"]
    assert "unverified" in plan["excluded"]["CS1006"]  # an unsettled map row joins nothing
