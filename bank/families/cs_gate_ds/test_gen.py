import json
import random
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.cs_gate_ds import gen


def test_shape_spread_and_determinism():
    items = gen.generate(0)
    assert items == gen.generate(0) and len(items) == 72
    assert not check_spread(items) and all(not check_item(i) for i in items)
    assert {i["tests"][0]["skill"] for i in items} == set(gen.SKILLS)
    assert all(set(i["hint"]) == {"nudge", "step"} for i in items)


def test_keys_match_the_recomputed_answer():
    for seed in range(2):
        for item, spec in gen.build(seed):
            key = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
            assert str(spec["answer"]) == key


def test_second_methods_agree_on_random_draws():
    r = random.Random(8)
    for _ in range(200):
        n = r.randint(3, 12)
        a = r.sample(range(1, 60), n)
        assert gen.ins_shifts(a) == gen.inversions(a)
        t = None
        for k in a:
            t = gen.bst_insert(t, k)
        assert gen.pre(t) == gen.pre_stack(t) and gen.ino(t) == gen.in_stack(t)
        assert gen.post(t) == gen.post_stack(t) and gen.level(t) == gen.level_buckets(t)
        assert gen.ino(t) == sorted(a)
        e = gen.rand_expr(r, 3)
        if e[0] != "n":
            assert gen.eval_postfix(gen.postfix(e)) == eval(gen.infix(e))  # noqa: S307  digits and + - * only
        h = list(a)
        for i in range(n // 2 - 1, -1, -1):
            gen.sift(h, i, n)
        assert h == gen.to_list(gen.heapify_tree(gen.to_tree(a)), n)
        assert all(h[i] >= h[c] for i in range(n) for c in (2 * i + 1, 2 * i + 2) if c < n)


def test_prim_equals_kruskal_on_random_graphs():
    r = random.Random(2)
    for _ in range(200):
        n = r.randint(3, 7)
        edges = [(r.randrange(v), v, r.randint(1, 40)) for v in range(1, n)]
        edges += [(u, v, r.randint(1, 40)) for u, v in (r.sample(range(n), 2) for _ in range(3))]
        assert gen.prim_weight(n, edges) == gen.kruskal_weight(n, edges)


def test_written_bytes_are_the_bank():
    p = Path(__file__).parents[2] / "out" / "cs_gate_ds.jsonl"
    if p.exists():
        assert [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] == \
            [json.loads(json.dumps(i)) for i in gen.generate(0)]
