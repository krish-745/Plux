"""The DQ tables: code map, prerequisite rows and reconcile."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import course_code_map as cm  # noqa: E402
import course_prereq as cp  # noqa: E402
import reconcile as rc  # noqa: E402


def test_matching_stays_inside_one_programme():
    columns = [
        {"course_code": "ME2103", "title": "Fluid Mechanics", "programme": "Mechanical Engineering", "semester": [3], "credits": 4.0},
        {"course_code": "CE2103", "title": "Fluid Mechanics", "programme": "Civil Engineering", "semester": [3], "credits": 4.0},
    ]
    views = {"me/me": [{"course_id": "MEX13", "course_name": "Fluid Mechanics", "semester": 3, "credits": 4.0}]}
    rows = cm.match(columns, views)
    assert [(r["x_code"], r["real_code"], r["status"]) for r in rows] == [("MEX13", "ME2103", "matched")]


def test_every_graph_course_has_one_real_code():
    rows = cm.build()
    assert {r["status"] for r in rows} <= {"matched", "paired"}
    assert all("|" in r["real_code"] for r in rows if r["status"] == "paired")
    assert not cm.real_codes_used_twice(rows)


def test_year_gate_needs_every_first_year_core_course():
    columns = [
        {"course_code": "MA1101", "programme": "P", "course_type": "Core", "semester": [1]},
        {"course_code": "MA1201", "programme": "P", "course_type": "Core", "semester": [2]},
        {"course_code": "XX2101", "programme": "P", "course_type": "Core", "semester": [3]},
        {"course_code": "XX3101", "programme": "P", "course_type": "Core", "semester": [5]},
    ]
    rule = {"rule_id": "R008", "quoted_text": "q", "clause_ref": {"source": "O", "clause": "8.4(a)", "page": 4}, "verified_by": "tech-3"}
    rows = cp.year_gate(columns, rule)
    assert [(r["course_code"], r["requires"]) for r in rows] == [("XX3101", ["MA1101", "MA1201"])]
    assert rows[0]["enforced"] and rows[0]["verified_by"] == ""
    report = cp.check(rows, columns)
    assert not report["unresolved_codes"] and not report["cycle_nodes"] and not report["enforced_not_offered_earlier"]


def test_background_lines_are_advice_and_drop_mode_spill():
    rows = cp.background([
        {"course_code": "CB3101", "prerequisites": "CB2202 (Mass Transfer-I)", "source": "C-CBE", "page": 9},
        {"course_code": "CS3202", "prerequisites": "offline", "source": "C-CSE", "page": 9},
        {"course_code": "ME2203", "prerequisites": "Engineering Mechanics (ME102) Course Learning Objectives The", "source": "C-ME", "page": 41},
    ])
    assert [(r["course_code"], r["requires"], r["enforced"]) for r in rows] == [("CB3101", ["CB2202"], False), ("ME2203", [], False)]
    assert rows[1]["text"] == "Engineering Mechanics (ME102)"


def test_cycles_are_found():
    assert cp.cyclic_nodes([("A", "B"), ("B", "A"), ("C", "D")]) == ["A", "B"]


def test_live_prereq_table_is_clean():
    _, report = cp.build()
    assert report["enforced_rows"] > 0
    assert not report["unresolved_codes"] and not report["cycle_nodes"] and not report["enforced_not_offered_earlier"]


def test_reconcile_finds_only_title_wording():
    report = rc.build()
    assert report["compared"] == 474 and report["by_field"]["semester"] == 0 and report["by_field"]["credits"] == 0


def test_evidence_has_every_block_and_full_provenance():
    import check

    e = check.evidence()
    assert set(e) == {"code_map", "prerequisites", "reconcile", "verified", "course_fields", "as_of", "provenance"}
    assert e["code_map"]["matched"] == e["code_map"]["graph_courses"]
    assert e["provenance"]["sources_with_locator_licence_as_of"] == e["provenance"]["sources"]
    assert all(e["provenance"]["rows_with_resolving_source"][f] == e["verified"][f]["rows"] for f in e["verified"])
    assert all(e["as_of"][f] == e["verified"][f]["rows"] for f in e["verified"])
