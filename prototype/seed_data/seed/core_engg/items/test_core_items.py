"""The shipped out.jsonl files must equal a fresh, deterministic run of core_items.py."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_items  # noqa: E402


def test_deterministic_and_matches_files():
    a, b = core_items.generate(), core_items.generate()
    assert a == b
    for course, rows in a.items():
        shipped = [json.loads(l) for l in (HERE / course / "out.jsonl").read_text().splitlines()]
        assert shipped == json.loads(json.dumps(rows, ensure_ascii=False, sort_keys=True)), course


def test_every_item_double_checked_and_mcq_consistent():
    for rows in core_items.generate().values():
        for x in rows:
            assert x["checked_by"] and " vs " in x["checked_by"] or x["format"] == "mcq", x["id"]
            if x["format"] == "mcq":
                assert len(x["options"]) == 4 and len(set(x["options"])) == 4
                assert x["distractor_reasons"]["ABCD".index(x["answer"])] == "correct"


def test_no_duplicate_stems():
    for course, rows in core_items.generate().items():
        stems = [x["question_text"] for x in rows]
        assert len(stems) == len(set(stems)), course
