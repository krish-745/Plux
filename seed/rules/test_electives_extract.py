"""The elective-group parser on inline lines shaped like the curriculum PDFs' text. Run: uvx pytest -q seed/rules"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import electives_extract as ex  # noqa: E402


def rows(text):
    return ex._rows([(4, line) for line in text.strip().splitlines()])


def test_wrapped_title_prefix_and_suffix():
    r = rows("""
Department Elective-II
Sl. Subject
1. CE4105 Stochastic Hydrology 3 0 0 3
Irrigation Engineering and Hydraulic
2. CE4106 3 0 0 3
Structures
""")
    assert [(x["slot"], x["codes"], x["title"]) for x in r] == [
        ("DE-II", ["CE4105"], "Stochastic Hydrology"),
        ("DE-II", ["CE4106"], "Irrigation Engineering and Hydraulic Structures"),
    ]
    assert r[1]["wrapped"] and not r[0]["wrapped"]


def test_code_line_without_numbers_joins_the_next_line():
    r = rows("""
Department Elective-I
CE4206 Fundamentals of Forensic Geotech
6 3 0 0 3
Engineering
""")
    assert (r[0]["codes"], r[0]["title"], r[0]["C"]) == (["CE4206"], "Fundamentals of Forensic Geotech Engineering", 3.0)


def test_ide_block_header_wraps_and_inline_labels_set_the_slot():
    r = rows("""
Interdisciplinary Elective (IDE) Courses for B. Tech. (Available to students other
than Dept. of ME)
IDE I: Construction Technology and
1. CE2206 3 0 0 3
Management
2. CE3105 IDE II: Green Building 3 0 0 3
""")
    assert [(x["kind"], x["slot"], x["title"]) for x in r] == [
        ("IDE", "IDE-I", "Construction Technology and Management"),
        ("IDE", "IDE-II", "Green Building"),
    ]


def test_missing_group_headings_are_inferred_from_list_restarts():
    r = rows("""
1. ME4103 Industrial Automation 3 0 0 3
2. ME4106 Energy Engineering 3 0 0 3
1. ME4201 Finite Element Method 3 0 0 3
""")
    assert [x["slot"] for x in r] == ["DE-I", "DE-I", "DE-II"]
    assert all(x["implicit"] for x in r)


def test_specialisation_tracks_carry_their_semester():
    r = rows("""
List of Elective for Semester VII and VIII:
Students will be required to choose at least 4 courses.
Specialization 1: Economic Theories
Semester-VII
1. HS4101 Game Theory 3 1 0 4
Semester-VIII
6. HS4201 Institutional Economics 3 1 0 4
""")
    assert [(x["slot"], x["semester"], x["C"]) for x in r] == [
        ("SPEC:Economic Theories", 7, 4.0), ("SPEC:Economic Theories", 8, 4.0)]


# T033 step 3: core rows from the semester tables (course_columns.py)
import course_columns as cc  # noqa: E402


def core(text):
    return cc._core([(2, line) for line in text.strip().splitlines()])


def test_core_rows_skip_slots_and_keep_paired_codes_together():
    r = core("""
Subject Code SEMESTER I L T P C
1. MA1101 Calculus and Linear Algebra 3 1 0 4.0
3. PH1101/PH1201 Physics 3 1 3 5.5
6. HS21XX HSS Elective I 3 0 0 3
5. XX31PQ IDE - II 3 0 0 3
TOTAL 15 2 13 23.5
""")
    assert [(x["code"], x["semester"]) for x in r] == [("MA1101", 1), ("PH1101", 1), ("PH1201", 1)]
    assert "paired code" in r[2]["note"]
    assert cc.year_of(1, ["PH1101", "PH1201"]) == [1, 2] and cc.year_of(2, ["PH1201", "PH1101"]) == [1, 2]
    assert cc.year_of(3, ["MA2101"]) == [3]


def test_two_wrapped_rows_in_a_row_split_their_lines():
    r = core("""
SEMESTER III L T P C
No. Code
Introduction to Metallurgical and
1. MM2101 3 0 0 3
Materials Engineering
Mineral Processing and Process
2. MM2102 3 0 3 4.5
Metallurgy
3. MM2103 Physical Metallurgy 3 0 0 3
""")
    assert [x["title"] for x in r] == ["Introduction to Metallurgical and Materials Engineering",
                                       "Mineral Processing and Process Metallurgy", "Physical Metallurgy"]


def test_a_row_with_no_code_is_kept_for_the_title_lookup():
    r = core("""
SEMESTER II L T P C
3. Chemistry 3 1 3 5.5
""")
    assert r[0]["code"] is None and r[0]["title"] == "Chemistry" and r[0]["C"] == 5.5


def test_semester_offered_is_across_programmes():
    folder = Path("/nonexistent")
    e = {"course_code": "CS3205", "title": "OOP", "programme": "A", "course_type": "DE", "slot": "DE-I", "semester": 6,
         "L": 3, "T": 0, "P": 0, "credits": 3, "source": "C-AIDS", "page": 4, "parse_note": None}
    rows, _ = cc.build(folder, {}, [e, {**e, "programme": "B", "semester": 7}], [])
    assert {r["semester_offered"] for r in rows} == {"both"}
    assert all(r["mode"] == cc.mode_of(r["mode_text"]) for r in rows)


def test_mode_reads_the_course_page_wording():
    assert cc.mode_of("Lectures and Tutorials") == "offline"
    assert cc.mode_of("O f fline") == "offline"
    assert cc.mode_of("Off-line") == "offline"
    assert cc.mode_of("Offline/online") == "blended"
    assert cc.mode_of("not published") == "not published"
    assert cc.mode_of("This course aims to provide an overview") == "not published"


def test_a_title_that_opens_above_and_closes_below_the_row():
    r = core("""
SEMESTER VIII L T P C
Project-II (Lab based project /
Industry oriented problem solving /
3 HS4299 Academic internship / Case Study / 0 0 16 8
Design thinking-based project-
Capstone Project)
TOTAL 6 2 16 16
""")
    assert r[0]["code"] == "HS4299" and r[0]["title"].startswith("Project-II (") and r[0]["title"].endswith("Capstone Project)")


def test_a_serial_with_no_dot_still_reads():
    r = core("""
SEMESTER VI L T P C
1 CS3201 Cyber Security 3 0 2 4
""")
    assert r[0]["code"] == "CS3201" and r[0]["semester"] == 6 and r[0]["C"] == 4
