import json
import random
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.cs_logic import gen


def test_shape_spread_and_determinism():
    items = gen.generate(0)
    assert items == gen.generate(0) and len(items) == 24
    assert not check_spread(items) and all(not check_item(i) for i in items)
    assert {i["tests"][0]["skill"] for i in items} == set(gen.SKILLS)


def test_keys_match_the_recomputed_answer():
    for seed in range(3):
        for item, spec in gen.build(seed):
            key = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
            assert str(spec["answer"]) == key


def test_the_two_truth_table_methods_agree():
    r = random.Random(3)
    for _ in range(300):
        f = gen.f_gen(r, 3)
        assert gen.table_tree(f) == gen.table_eval(f)


def test_rewrites_split_into_equivalences_and_slips():
    r = random.Random(5)
    for _ in range(300):
        f = gen.f_gen(r, 3)
        good, _ = gen.rewrites(f)
        assert all(gen.table_tree(g) == gen.table_tree(f) for g in good)


def test_valid_and_invalid_schemas_are_what_they_say():
    a, b, c = (("v", x) for x in "pqr")
    valid, invalid = gen.schemas(a, b, c)
    assert all(gen.entails(p, q) and gen.entails_bits(p, q) for p, q, _ in valid)
    assert not any(gen.entails(p, q) or gen.entails_bits(p, q) for p, q, _ in invalid)


def test_written_bytes_are_the_bank():
    p = Path(__file__).parents[2] / "out" / "cs_logic.jsonl"
    if p.exists():
        assert [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] == \
            [json.loads(json.dumps(i)) for i in gen.generate(0)]
