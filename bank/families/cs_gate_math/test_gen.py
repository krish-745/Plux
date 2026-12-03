import json
import random
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.cs_gate_math import gen


def test_shape_spread_and_determinism():
    items = gen.generate(0)
    assert items == gen.generate(0) and len(items) == 6 * len(gen.SKILLS)
    assert not check_spread(items) and all(not check_item(i) for i in items)
    assert {i["tests"][0]["skill"] for i in items} == set(gen.SKILLS)
    assert all(set(i["hint"]) == {"nudge", "step"} for i in items)


def test_keys_match_recomputed_specs():
    for seed in range(2):
        for item, spec in gen.build(seed):
            key = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
            assert str(spec["answer"]) == key


def test_independent_methods_on_random_draws():
    rng = random.Random(17)
    for _ in range(200):
        m = rng.randint(7, 50)
        a = rng.randrange(1, m)
        assert gen.inv_euclid(a, m) == gen.inv_search(a, m)
        n = rng.randint(2, 200)
        assert gen.is_prime_loop(n) == gen.is_prime_set(n)
        base, exp, mod = rng.randint(1, 20), rng.randint(0, 20), rng.randint(2, 50)
        assert pow(base, exp, mod) == gen.pow_loop(base, exp, mod)


def test_written_bytes_are_the_bank():
    p = Path(__file__).parents[2] / "out" / "cs_gate_math.jsonl"
    if p.exists():
        assert [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] == \
            [json.loads(json.dumps(i)) for i in gen.generate(0)]
