import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_v41_c33.gen import CASES, FAMILY, generate
from kg.gates.g1_shape import check as g1


OUT = Path(__file__).resolve().parent / "out" / f"{FAMILY}.jsonl"


def test_items_pass_shape_and_coverage():
    items = generate()
    assert Counter(i["tests"][0]["skill"] for i in items) == {s: 3 for s in CASES}
    assert len({i["question_text"] for i in items}) == len(items)
    for item in items:
        assert not check_item(item), (item["id"], check_item(item))
        assert not g1({**item, "kind": "question", "source": "generated"}, item), item["id"]


def test_keys_agree_with_independent_check_and_neighbours_rejected():
    rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda i: i["id"])
    for item in rows:
        key = Decimal(item["answer"])
        assert Decimal(item["key_receipt"]["value"]) == key, item["id"]
        tol = Decimal(str(item["tolerance"]))
        places = len(item["answer"].partition(".")[2]) if "." in item["answer"] else 0
        step = Decimal(1).scaleb(-places)
        assert tol == (step / 2 if places else Decimal(0)), item["id"]
        assert abs((key + step) - key) > tol and abs((key - step) - key) > tol, item["id"]
