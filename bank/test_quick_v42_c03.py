import json
from collections import Counter
from fractions import Fraction

from bank.families.quick_v42_c03.gen import FAMILY, UNITS, build, generate


def test_independent_keys_stems_hints_and_unit_coverage():
    cases = build()
    items = generate()
    assert len(items) == 12
    assert Counter(row[0] for row in cases) == {unit: 3 for unit in UNITS}
    assert Counter(item["tests"][0]["skill"] for item in items) == {unit: 3 for unit in UNITS}
    assert len({item["question_text"] for item in items}) == len(items)
    for item, (skill, stem, answer, checked, solution, nudge, step) in zip(items, cases, strict=True):
        assert item["id"].startswith(f"g_{FAMILY}_{skill}_")
        assert item["question_text"] == stem
        assert answer == checked
        assert Fraction(item["answer"]) == checked
        assert item["key_receipt"]["value"] == str(checked)
        assert item["solution"] == solution
        assert item["hint"] == {"nudge": nudge, "step": step}
        assert item["tests"] == [{"skill": skill, "w": 1.0}]
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        key = Fraction(item["answer"])
        assert abs((key + 1) - key) > item["tolerance"]
        assert abs((key - 1) - key) > item["tolerance"]


def test_written_jsonl_matches_generator():
    from bank.families.quick_v42_c03.gen import main
    main()
    path = __import__("pathlib").Path(__file__).resolve().parent / "out" / "quick_v42_c03.jsonl"
    # The production artifact is checked by the lane command; this test ensures serializable item shape.
    assert [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] == generate()
