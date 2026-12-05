import json
from pathlib import Path

import pytest

from bank.common import OUT, band, check_item, item_graph
from bank.families.core_engg import COURSES, REVIEW, disagreed_ids
from kg.gates.g1_shape import check as check_shape
from kg.gates.keygates import family_items, g4_wrong, stored
from kg.hint_check import leaks

STAGED = REVIEW.parent.parent / "items"


@pytest.mark.parametrize("course", COURSES)
def test_reviewed_items_are_reproducible_and_loadable(course):
    family = f"core_{course}"
    fresh = family_items(family)
    published = stored(family)
    source_rows = map(json.loads, (STAGED / course / "out.jsonl").read_text(encoding="utf-8").splitlines())
    source = {row["id"]: row for row in source_rows if row["id"] not in disagreed_ids()}

    assert {row["id"] for row in fresh} == source.keys()
    assert len(fresh) == len({row["question_text"] for row in fresh}) == len(source)
    assert g4_wrong(published, fresh) == []
    expected = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in fresh)
    assert (OUT / f"{family}.jsonl").read_bytes() == expected.encode("utf-8")

    for row in published:
        before = source[row["id"]]
        assert row["family"] == family and item_graph(row) == "me"
        assert check_item(row) == [], row["id"]
        assert check_shape({**row, "kind": "question"}, row) == [], row["id"]
        assert band(row["difficulty_raw"]) == before["level"]
        assert row["tests"] == before["tests"]
        assert sum(test["w"] for test in row["tests"]) == 1
        for rung in ("nudge", "step"):
            assert leaks(row["format"], row["answer"], row.get("options"), row["hint"][rung]) == [], row["id"]
        if row["id"] == "g_core_mex14_0022":
            assert row["answer"] == "0" and row["tolerance"] == 0
        else:
            assert row["answer"] == before["answer"]
            assert row.get("options") == before.get("options")
            if row["format"] == "numeric":
                assert abs(row["answer_value"] - before["check_value"]) <= row["tolerance"]
