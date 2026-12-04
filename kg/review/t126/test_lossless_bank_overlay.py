import copy
import json
import tempfile
from pathlib import Path

import pytest

from lossless_bank_overlay import graph_only_rows, normalized_seed_sha256


def write_seed(seed, payload, newline="\n"):
    folder = seed / "cs"
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in payload.items():
        text = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
        (folder / f"{name}.json").write_bytes(text.replace("\n", newline).encode("utf-8"))


def sample_payload():
    return {
        "kg_courses": [{"id": "course:one", "name": "Course one", "course_code": "TEST", "credits": 4}],
        "kg_notes": [{"id": "note:one", "name": "Note one", "note_text": "Line one\r\nLine two", "pages": [1]}],
        "kg_resources": [{"id": "resource:one", "name": "Resource one", "summary": "Allowed summary", "duration_s": 5}],
    }


@pytest.mark.parametrize(
    ("table", "field", "replacement"),
    (
        ("kg_courses", "name", "Updated course"),
        ("kg_notes", "note_text", "Updated note text"),
        ("kg_resources", "summary", "Updated resource summary"),
    ),
)
def test_normalized_seed_digest_covers_graph_row_values(table, field, replacement):
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
        root = Path(temp)
        original = sample_payload()
        changed = copy.deepcopy(original)
        changed[table][0][field] = replacement
        left, right = root / "left", root / "right"
        write_seed(left, original)
        write_seed(right, changed)

        assert normalized_seed_sha256(left) != normalized_seed_sha256(right)


def test_normalized_seed_digest_ignores_row_order_and_line_endings():
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
        root = Path(temp)
        original = sample_payload()
        original["kg_courses"].append({"id": "course:two", "name": "Course two", "course_code": "TEST2", "credits": 3})
        reversed_rows = {name: list(reversed(rows)) for name, rows in original.items()}
        left, right = root / "left", root / "right"
        write_seed(left, original, newline="\n")
        write_seed(right, reversed_rows, newline="\r\n")

        assert normalized_seed_sha256(left) == normalized_seed_sha256(right)


def test_graph_only_overlay_omits_bank_rows_and_protected_relationships():
    data = {
        "nodes": [("q:one", "question", "seed"), ("skill:bank", "skill", "seed"), ("skill:new", "skill", "source")],
        "questions": [("q:one", "question", None, None, "opaque", None, None)],
        "qsources": [("q:one", "sha", None, None, None, None, None)],
        "answers": [("q:one", None, "opaque", None)],
        "grading": [("q:one", None, None, None, None, None, None)],
        "hints": [("q:one", None, None)],
        "courses": [], "topics": [], "skills": [], "goals": [], "notes": [], "resources": [],
        "edges": [("q:one", "skill:bank", "tests", 1.0), ("skill:new", "skill:bank", "requires", 0.5)],
    }

    overlay = graph_only_rows(data, {"q:one", "skill:bank"})

    assert all(not overlay[key] for key in ("questions", "qsources", "answers", "grading", "hints"))
    assert overlay["nodes"] == [("skill:new", "skill", "source")]
    assert overlay["edges"] == [("skill:new", "skill:bank", "requires", 0.5)]