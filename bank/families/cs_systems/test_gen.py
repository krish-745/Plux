import json
import random
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.cs_systems import gen


def test_shape_spread_and_determinism():
    items = gen.generate(0)
    assert items == gen.generate(0) and len(items) == 60
    assert not check_spread(items) and all(not check_item(i) for i in items)
    assert {i["tests"][0]["skill"] for i in items} == set(gen.SKILLS)


def test_keys_match_the_recomputed_answer():
    for seed in range(3):
        for item, spec in gen.build(seed):
            key = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
            assert str(spec["answer"]) == key


def test_the_two_ways_agree_on_random_draws():
    import random
    r = random.Random(2)
    for _ in range(300):
        refs = [r.randrange(5) for _ in range(r.randint(6, 16))]
        for policy in ('FIFO', 'LRU', 'OPT'):
            assert gen.faults_queue(refs, 3, policy) == gen.faults_stamp(refs, 3, policy), (refs, policy)
    routes = [('10.1.0.0/16', 'e0'), ('10.1.2.0/24', 'e1'), ('10.0.0.0/8', 'e2'), ('0.0.0.0/0', 'e3')]
    for d in ('10.1.2.3', '10.1.9.9', '10.9.9.9', '11.1.1.1'):
        assert gen.lpm_ip(routes, d) == gen.lpm_int(routes, d)


def test_written_bytes_are_the_bank():
    p = Path(__file__).parents[2] / "out" / "cs_systems.jsonl"
    if p.exists():
        assert [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] == \
            [json.loads(json.dumps(i)) for i in gen.generate(0)]
