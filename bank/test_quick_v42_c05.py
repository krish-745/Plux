import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.families.quick_v42_c05 import gen as family
from bank.families.quick_check import numeric_key


OUT = Path(__file__).parent / "out" / "quick_v42_c05.jsonl"


def test_generated_items_have_independently_checked_numeric_keys_and_shape():
    items = family.generate(0)
    rows = [json.loads(line) for line in OUT.read_text().splitlines()]
    assert items == rows
    assert len(items) == 36
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert counts == {skill: 6 for skill in family.BUILDERS}
    for item in items:
        assert item["format"] == "numeric"
        assert item["source_kind"] == "generated" and item["needs_figure"] is False
        assert item["tests"][0]["w"] == 1.0
        assert item["answer"] == numeric_key(_case_for(item).checked)
        assert item["tolerance"] == 0
        assert item["key_receipt"]["value"] == str(_case_for(item).checked)
        assert set(item["hint"]) == {"nudge", "step"}
        answer = Decimal(item["answer"])
        assert abs((answer - 1) - answer) > Decimal(str(item["tolerance"]))
        assert abs((answer + 1) - answer) > Decimal(str(item["tolerance"]))


def _case_for(item):
    skill = item["tests"][0]["skill"]
    prompt = item["question_text"]
    from random import Random

    rng = Random(f"0:{skill}")
    prompts = set()
    for variant in range(6):
        level, builder = divmod(variant, 2)
        fn = (family.BUILDERS[skill], family.ALTERNATES[skill])[builder]
        for _ in range(32):
            case = fn(rng, level)
            if case.prompt not in prompts:
                break
        else:
            raise AssertionError("generator could not produce a distinct stem")
        prompts.add(case.prompt)
        if case.prompt == prompt:
            return case
    raise AssertionError(f"no source case for {item['id']}")
