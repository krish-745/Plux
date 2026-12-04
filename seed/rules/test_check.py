"""The rules-table checks pass on the real tables and catch each kind of bad row. Run: python3 -m pytest -q seed/rules"""

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402

HERE = Path(__file__).resolve().parent


def copy(tmp_path):
    for f in ("minor.jsonl", "rule.jsonl", "sources.csv", "rule.csv", "open_elective.jsonl"):
        shutil.copy(HERE / f, tmp_path / f)
    return tmp_path


def edit(path, name, fn):
    rows = [json.loads(x) for x in (path / name).read_text().splitlines() if x.strip()]
    rows = fn(rows)
    (path / name).write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_real_tables_pass():
    errors, _ = check.check()
    assert errors == []


def test_release_needs_every_row_verified():
    errors, waiting = check.check(release=True)
    assert len(errors) == len(waiting)


def test_dq12_fails_without_minor_eligibility(tmp_path):
    d = copy(tmp_path)
    edit(d, "rule.jsonl", lambda rs: [r for r in rs if r["kind"] != "minor_cgpa"])
    assert any("DQ-12" in e and "minor eligibility" in e for e in check.check(here=d)[0])


def test_unknown_source_and_missing_quote_fail(tmp_path):
    d = copy(tmp_path)

    def bad(rs):
        rs[0]["clause_ref"]["source"] = "Z"
        rs[1]["quoted_text"] = " "
        return rs
    edit(d, "rule.jsonl", bad)
    errs = check.check(here=d)[0]
    assert any("not in sources.csv" in e for e in errs) and any("no quoted_text" in e for e in errs)


def test_not_published_cannot_carry_a_value(tmp_path):
    d = copy(tmp_path)

    def bad(rs):
        for r in rs:
            if r["status"] == "not published":
                r["value"] = 30
                break
        return rs
    edit(d, "rule.jsonl", bad)
    assert any("not published but a value" in e for e in check.check(here=d)[0])


def test_guessed_cutoff_and_bad_code_fail(tmp_path):
    d = copy(tmp_path)

    def bad(ms):
        ms[0]["cgpa_min"] = "about 7"
        ms[0]["slots"][0]["courses"][0]["code"] = "cb21"
        return ms
    edit(d, "minor.jsonl", bad)
    errs = check.check(here=d)[0]
    assert any("cgpa_min" in e for e in errs) and any("bad course code" in e for e in errs)


def test_real_address_fails(tmp_path):
    d = copy(tmp_path)
    edit(d, "minor.jsonl", lambda ms: [{**ms[0], "page": "https://example.org/x.pdf"}] + ms[1:])
    assert any("real web address" in e for e in check.check(here=d)[0])


def test_planner_csv_drift_fails(tmp_path):
    p = copy(tmp_path)
    edit(p, "rule.jsonl", lambda rows: [dict(r, value=30) if r["rule_id"] == "R001" else r for r in rows])
    errors, _ = check.check(here=p)
    assert any("rule.csv is out of date" in e for e in errors)


def test_planner_csv_has_the_four_limits():
    import export_planner
    text = (HERE / "rule.csv").read_text()
    for kind in export_planner.KIND_MAP.values():
        assert f",{kind},institute," in text


def test_elective_bad_slot_and_type_fail(tmp_path):
    p = copy(tmp_path)
    edit(p, "open_elective.jsonl", lambda rows: [dict(rows[0], slot="Elective 1", course_type="OPEN")] + rows[1:])
    errors, _ = check.check(here=p)
    assert any("slot 'Elective 1'" in e for e in errors)
    assert any("course_type 'OPEN'" in e for e in errors)


def test_elective_duplicate_and_unknown_source_fail(tmp_path):
    p = copy(tmp_path)
    edit(p, "open_elective.jsonl", lambda rows: rows + [dict(rows[0], source="C-NOPE")])
    errors, _ = check.check(here=p)
    assert any("duplicate id" in e for e in errors)
    assert any("C-NOPE" in e for e in errors)


def test_elective_rows_wait_for_a_person(tmp_path):
    p = copy(tmp_path)
    edit(p, "open_elective.jsonl", lambda rows: [dict(rows[0], verified_by="")] + rows[1:])
    errors, waiting = check.check(release=True, here=p)
    assert any(w.startswith("elective ") for w in waiting)
    assert any(e.startswith("DQ-06: elective ") for e in errors)


def test_a_two_title_code_waits_until_noted(tmp_path):
    p = copy(tmp_path)
    edit(p, "open_elective.jsonl", lambda rows: [dict(r, parse_note=None) if r["course_code"] == "ME4103" else r for r in rows])
    _, waiting = check.check(here=p)
    assert any("ME4103 has 2 titles" in w for w in waiting)


def test_open_elective_rows_drift_fails(tmp_path):
    p = copy(tmp_path)
    edit(p, "rule.jsonl", lambda rows: [r for r in rows if r["rule_id"] != "OE-CS2207"])
    errors, _ = check.check(here=p)
    assert any("OE- open_elective rows" in e for e in errors)


def test_minor_semesters_are_code_derived():
    minors = check.load("minor.jsonl")
    assert all(isinstance(m["earliest_start_sem"], int) for m in minors)
    cbe = {c["code"]: c for s in minors[0]["slots"] for c in s["courses"]}
    assert cbe["CB2202"]["semester"] == 4 and cbe["CB2202"]["printed_semester"] == 6


# T241: the ordinance rules the planner must respect exist as checked rows
T241_KINDS = {
    "summer_courses_max", "standing_cpi_min", "standing_continue_approval", "duration_normal_sem",
    "duration_max_sem", "withdrawal_counts_in_duration", "elective_min_registrations", "attendance",
    "grade_points", "pass_grade", "repeat_grade_index", "backlog_elective_replace", "eaa_window",
    "eaa_grading", "branch_change", "overload_from_sem", "overload_cgpa", "overload_courses_max",
}


def test_t241_rule_kinds_exist_and_are_checked():
    rows = [json.loads(x) for x in (HERE / "rule.jsonl").read_text().splitlines() if x.strip()]
    by_kind = {r["kind"]: r for r in rows}
    assert T241_KINDS - set(by_kind) == set()
    for k in T241_KINDS:
        r = by_kind[k]
        assert r["status"] in {"published", "team-confirmed"}, k
        assert r["verified_by"] and r["quoted_text"] and r["clause_ref"]["clause"], k
    assert by_kind["grade_points"]["value"]["DD"] == 4 and by_kind["grade_points"]["value"]["F"] == 0


ALIAS_FILES = ("rule.jsonl", "minor.jsonl", "open_elective.jsonl", "elective_syllabus.jsonl")


def test_every_course_code_has_an_alias():
    """Every real code in the exported rows maps through pipeline/codes.py, so to_alias() leaves none behind."""
    import pytest
    repo = HERE.parent.parent
    if not (repo / "pipeline" / "course_aliases.json").exists():
        pytest.skip("pipeline/course_aliases.json is internal and not in this checkout")
    sys.path.insert(0, str(repo / "pipeline"))
    import codes
    left = {}
    for f in ALIAS_FILES:
        aliased = codes.to_alias((HERE / f).read_text(encoding="utf-8"))
        real = {a + b for a, b in codes.CODE.findall(aliased)}  # aliases (CSX07) never match CODE
        if real:
            left[f] = sorted(real)
    assert left == {}
