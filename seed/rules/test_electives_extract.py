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
