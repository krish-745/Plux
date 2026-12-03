"""The course-page readers on rows shaped like the curriculum PDFs. Run: uvx pytest -q seed/rules"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import syllabus_extract as sx  # noqa: E402


def test_letter_spaced_and_double_codes():
    assert sx.codes_in("H S 4103 HS4107") == ["HS4103", "HS4107"]
    assert sx.codes_in("M E 4101") == ["ME4101"]


def test_table_block_continues_over_a_page_and_drops_the_plo_line():
    rows = [
        (47, ["Course Number", "CS3205"]),
        (47, ["Course Credit\n(L-T-P-C)", "3-0-0-3"]),
        (47, ["Course Title", "Object-Oriented Programming"]),
        (47, ["Learning Objectives", "Complies with PLO-1a\nTo introduce OOP."]),
        (47, ["Course Outline", "1. Classes and objects"]),
        (48, ["", "2. Inheritance"]),
        (48, ["Course Number", "CS3206"]),
        (48, ["Course Outline", "Agile"]),
    ]
    a, b = sx.blocks_from_tables(rows)
    assert a["codes"] == ["CS3205"] and b["codes"] == ["CS3206"]
    assert sx.clean(a["objectives"]) == "To introduce OOP."
    assert sx.clean(a["outline"]) == "1. Classes and objects\n2. Inheritance"


def test_code_in_the_value_column_with_an_empty_label_starts_a_block():
    rows = [(72, ["", "CE4202 Introduction to Soil Structure Interaction"]),
            (72, ["Course Outline", "Beams on elastic foundation"])]
    (a,) = sx.blocks_from_tables(rows)
    assert a["codes"] == ["CE4202"] and a["outline"] == "Beams on elastic foundation"


def test_heading_cells_do_not_leak_into_the_last_field():
    rows = [(77, ["Course Number", "ME4201"]), (77, ["Learning Mode", "Class room lecture"]),
            (77, ["", "Course objectives"]), (77, ["", "Course Content"])]
    (a,) = sx.blocks_from_tables(rows)
    assert a["mode"] == "Class room lecture"


def lines(text, page=1):
    return [(page, [(10.0 * i, w) for i, w in enumerate(t.split())]) for t in text.strip().splitlines()]


def test_headings_reader_stops_at_the_next_course():
    page = lines("""
Course Number ME4207
Course Objectives
Complies with PLOs 1 and 4
• Formulate equations.
Course Content
1. Introduction
90
Course Name Next Course
Course Number ME4208
Course Content
other
""")
    b = sx.blocks_from_headings(page, "ME4207")
    assert sx.clean(b["objectives"]) == "• Formulate equations."
    assert b["outline"] == "1. Introduction"


def test_words_reader_joins_a_two_line_label():
    page = [
        (36, [(10, "Course"), (40, "Number"), (100, "HS2107")]),
        (36, [(10, "Learning"), (100, "This"), (120, "course")]),
        (36, [(10, "Objectives"), (100, "examines"), (130, "diaspora.")]),
        (36, [(10, "Course"), (100, "Diaspora"), (130, "highlights")]),
        (36, [(10, "Description"), (100, "migrant"), (130, "lives.")]),
    ]
    b = sx.blocks_from_words(page, "HS2107")
    assert b["objectives"] == "This course\nexamines diaspora."
    assert b["description"] == "Diaspora highlights\nmigrant lives."
