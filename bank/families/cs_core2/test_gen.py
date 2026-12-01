import json
import random
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.cs_core2 import gen


def test_shape_spread_and_determinism():
    items = gen.generate(0)
    assert items == gen.generate(0) and len(items) == 48
    assert not check_spread(items) and all(not check_item(i) for i in items)
    assert {i["tests"][0]["skill"] for i in items} == set(gen.SKILLS)
    assert all(set(i["hint"]) == {"nudge", "step"} for i in items)


def test_keys_match_the_recomputed_answer():
    for seed in range(3):
        for item, spec in gen.build(seed):
            key = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
            assert str(spec["answer"]) == key
            if "check" in spec:
                assert spec["check"]()


def test_closure_agrees_with_a_second_fixpoint_on_random_fd_sets():
    r = random.Random(4)

    def closure2(attrs, fds):  # saturate by repeatedly applying every FD to every subset reached so far
        reached = {frozenset(attrs)}
        frontier = [frozenset(attrs)]
        while frontier:
            s = frontier.pop()
            for lhs, rhs in fds:
                t = s | frozenset(rhs) if set(lhs) <= s else s
                if t not in reached:
                    reached.add(t)
                    frontier.append(t)
        return set(max(reached, key=len))
    for _ in range(300):
        R = "ABCDE"
        fds = [("".join(sorted(r.sample(R, r.randint(1, 2)))), r.choice(R)) for _ in range(r.randint(1, 4))]
        a = "".join(sorted(r.sample(R, r.randint(1, 3))))
        assert gen.closure(a, fds) == closure2(a, fds)


def test_row_ops_and_rank_two_ways():
    r = random.Random(6)
    for _ in range(100):
        M = [[r.randint(-3, 4) for _ in range(4)] for _ in range(3)]
        ops = [("add", 0, 1, 2), ("scale", 2, 0, -1), ("swap", 0, 2, 0)]
        assert gen.apply_ops(M, ops) == gen.apply_matrices(M, ops)
        assert gen.rank_elim(M) == gen.rank_minors(M)


def test_written_bytes_are_the_bank():
    p = Path(__file__).parents[2] / "out" / "cs_core2.jsonl"
    if p.exists():
        assert [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] == \
            [json.loads(json.dumps(i)) for i in gen.generate(0)]
