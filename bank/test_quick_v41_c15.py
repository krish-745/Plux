import json
from decimal import Decimal
from pathlib import Path

from kg.gates.g1_shape import check

from bank.families.quick_v41_c15 import gen


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "bank" / "out" / "quick_v41_c15.jsonl"


def test_generated_items_match_independent_checks_and_tolerance():
    items = gen.generate_items()
    records = {item["id"]: values for item, values in zip(items, gen.generate()[1].values(), strict=True)}
    packaged = [json.loads(line) for line in OUTPUT.read_text().splitlines()]
    assert packaged == items
    assert len(items) == 21
    assert len({item["question_text"] for item in items}) == len(items)
    assert {item["tests"][0]["skill"] for item in items} == set(gen.DATA)
    for skill in gen.DATA:
        assert sum(item["tests"][0]["skill"] == skill for item in items) >= 3
    for item in items:
        case, result, checked = records[item["id"]]
        assert result == checked
        assert Decimal(item["answer"]) == Decimal(str(result)).quantize(Decimal(1).scaleb(-_places(item)))
        places = _places(item)
        step = Decimal(1).scaleb(-places)
        assert item["tolerance"] == (float(step / 2) if places else 0)
        key = Decimal(item["answer"])
        assert abs((key - step) - key) > Decimal(str(item["tolerance"]))
        assert abs((key + step) - key) > Decimal(str(item["tolerance"]))
        assert not check({**item, "kind": "question", "source": "generated"}, item)
        assert len(item["hint"]) == 2
        assert item["solution"]


def _places(item):
    marker = "rounded to "
    if marker not in item["question_text"]:
        return 0
    return int(item["question_text"].rsplit(marker, 1)[1].split(" places", 1)[0])
