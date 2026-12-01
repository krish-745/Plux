from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.cs_automata import gen


def test_shape_spread_and_determinism():
    items = gen.generate(0)
    assert items == gen.generate(0)
    assert len(items) == 48
    assert not check_spread(items)
    assert all(not check_item(i) for i in items)
    assert {i["tests"][0]["skill"] for i in items} == set(gen.SKILLS)


def test_every_key_agrees_with_the_second_method():
    for seed in range(3):
        for item, spec in gen.build(seed):
            key = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
            assert str(spec["answer"]) == key, item["id"]
            if "check" in spec:
                assert spec["check"](), item["id"]


def test_the_two_methods_differ_in_code_and_agree_in_value():
    import random
    r = random.Random(1)
    for _ in range(200):
        k = r.choice([2, 3, 4])
        delta = [{c: r.randrange(k) for c in "ab"} for _ in range(k)]
        w = "".join(r.choice("ab") for _ in range(r.randint(1, 9)))
        assert gen.dfa_run(delta, w) == gen.dfa_compose(delta, w)
    for _ in range(100):
        tree = gen.rx_gen(r, 3)
        s = gen.rx_str(tree)
        import re
        for w in gen.strings(4):
            assert bool(re.fullmatch(s, w)) == gen.rx_match_deriv(tree, w), (s, w)


def test_written_bytes_are_the_bank():
    expected = (Path(__file__).parents[2] / "out" / "cs_automata.jsonl")
    if expected.exists():
        import json
        assert [json.loads(x) for x in expected.read_text(encoding="utf-8").splitlines()] == \
            [json.loads(json.dumps(i)) for i in gen.generate(0)]
