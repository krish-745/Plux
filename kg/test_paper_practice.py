from datetime import date

from kg.paper_signals import Result
from kg.paper_practice import Candidate, Slot, mock_spec, practice_set


def candidate(item_id, *, format="mcq", marks=2, source="pyq", year=2024,
              eligible=True, course_code="CSX01", exam_kind="MSE"):
    return Candidate(item_id, "v1", course_code, exam_kind, format, marks,
                     source, year, eligible)


def test_practice_set_matches_format_and_marks_and_prefers_pyq_with_truthful_labels():
    slots = [Slot("mcq", 2), Slot("numeric", 5)]
    candidates = [
        candidate("gen", source="generated", year=None),
        candidate("past", year=2023),
        candidate("num", format="numeric", marks=5, year=2022),
    ]

    result = practice_set("CSX01", "MSE", slots, candidates)

    assert result.state == "ok"
    assert result.data == [
        {"item_id": "past", "bank_version": "v1", "format": "mcq",
         "marks": 2, "label": "past paper, 2023"},
        {"item_id": "num", "bank_version": "v1", "format": "numeric",
         "marks": 5, "label": "past paper, 2022"},
    ]


def test_practice_set_excludes_ineligible_wrong_course_and_non_pyq_sources():
    candidates = [
        candidate("ineligible", eligible=False),
        candidate("wrong-course", course_code="CSX02"),
        candidate("derived", source="derived"),
        candidate("tutorial", source="tutorial"),
        candidate("assignment", source="assignment"),
        candidate("quiz", source="quiz"),
        candidate("unlabelled", year=None),
    ]

    result = practice_set("CSX01", "MSE", [Slot("mcq", 2)], candidates)

    assert result.state == "unavailable"
    assert result.data is None


def test_practice_set_uses_generated_when_no_usable_past_paper_and_never_reuses_item():
    generated = candidate("gen", source="generated", year=None)
    result = practice_set("CSX01", "MSE", [Slot("mcq", 2), Slot("mcq", 2)],
                         [generated])
    assert result.state == "unavailable"
    assert result.data is None

    result = practice_set("CSX01", "MSE", [Slot("mcq", 2)], [generated])
    assert result.state == "ok"
    assert result.data[0]["label"] == "generated"


def test_practice_set_never_uses_pyq_from_other_exam_kind():
    result = practice_set("CSX01", "MSE", [Slot("mcq", 2)], [
        candidate("other-exam", exam_kind="ESE"),
        candidate("generated", source="generated", year=None),
    ])
    assert result.state == "ok"
    assert result.data[0]["item_id"] == "generated"
    assert result.data[0]["label"] == "generated"


def test_practice_set_chooses_newest_pyq_year_first():
    result = practice_set("CSX01", "MSE", [Slot("mcq", 2)], [
        candidate("older", year=2022),
        candidate("newer", year=2025),
    ])
    assert result.state == "ok"
    assert result.data[0]["item_id"] == "newer"
    assert result.data[0]["label"] == "past paper, 2025"


def test_practice_set_empty_blueprint_is_unavailable():
    result = practice_set("CSX01", "MSE", [], [])
    assert result.state == "unavailable"
    assert result.data is None


def test_mock_spec_not_ok_states():
    complete = Result("ok", "", [{"item_id": "fixture"}])
    incomplete = Result("unavailable", "missing", None)
    args = (date(2026, 12, 10), 3600, [Slot("mcq", 2)])

    assert mock_spec(*args, complete, False, date(2026, 12, 1)).state == "blocked"
    assert mock_spec(date(2026, 11, 30), 3600, [Slot("mcq", 2)], complete,
                     True, date(2026, 12, 1)).state == "empty"
    assert mock_spec(*args, incomplete, True, date(2026, 12, 1)).state == "unavailable"
    assert mock_spec(args[0], None, args[2], complete, True,
                     date(2026, 12, 1)).state == "unavailable"
    assert mock_spec(args[0], args[1], [], complete, True,
                     date(2026, 12, 1)).state == "unavailable"
    assert mock_spec(None, args[1], args[2], complete, True,
                     date(2026, 12, 1)).state == "unavailable"


def test_mock_spec_complete_inputs_still_says_not_built_yet():
    result = mock_spec(date(2026, 12, 10), 3600, [Slot("mcq", 2)],
                       Result("ok", "", [{"item_id": "fixture"}]), True,
                       date(2026, 12, 1))
    assert result.state == "unavailable"
    assert result.reason == "timed mock not built yet"
    assert result.data is None
