"""Tests for the gate_numeric6 question family."""
import ast
from collections import Counter
from fractions import Fraction
import heapq
import json
import math
from pathlib import Path
import re

from bank.common import band, check_item, check_spread
from bank.families.gate_numeric6.generate import SKILLS, generate


def _stored_answer_float(item: dict) -> float:
    if item["format"] == "numeric":
        return float(Fraction(item["answer"]))
    return float(item["options"]["ABCD".index(item["answer"])])


def test_all_items_pass_check_item_and_spread():
    items = generate(0)
    assert len(items) == 120
    assert not check_spread(items)
    assert len({it["id"] for it in items}) == len(items)
    assert len({it["question_text"] for it in items}) == len(items)
    for it in items:
        assert not check_item(it), f"{it['id']}: {check_item(it)}"
        assert it["family"] == "gate_numeric6"
        assert it["id"].startswith("g_gate_numeric6_")

    counts_per_skill = Counter(t["skill"] for it in items for t in it["tests"])
    assert set(counts_per_skill) == set(SKILLS)
    assert all(c >= 5 for c in counts_per_skill.values())


def test_deterministic_and_matches_published_jsonl():
    items_a = generate(0)
    items_b = generate(0)
    serialize = lambda rows: "".join(
        json.dumps(it, ensure_ascii=False, sort_keys=True) + "\n"
        for it in sorted(rows, key=lambda x: x["id"])
    ).encode("utf-8")
    bytes_a = serialize(items_a)
    bytes_b = serialize(items_b)
    assert bytes_a == bytes_b
    published = (Path("bank/out") / "gate_numeric6.jsonl").read_bytes()
    assert bytes_a == published


def test_mcq_and_numeric_mix_and_key_balance():
    items = generate(0)
    formats = Counter(it["format"] for it in items)
    assert formats["numeric"] >= 40
    assert formats["mcq"] >= 40
    keys = Counter(it["answer"] for it in items if it["format"] == "mcq")
    total_mcq = sum(keys.values())
    assert all(0.15 <= keys[k] / total_mcq <= 0.35 for k in "ABCD")


def test_difficulty_bands_covered():
    items = generate(0)
    bands = Counter(band(it["difficulty_raw"]) for it in items)
    assert bands["easy"] == 40
    assert bands["medium"] == 40
    assert bands["hard"] == 40


def test_independent_resolve_20_items():
    """Independently parse stems and re-solve 20 items (one per skill)."""
    items = generate(0)
    by_skill = {}
    for it in items:
        sk = it["tests"][0]["skill"]
        by_skill.setdefault(sk, []).append(it)

    checked = 0

    # 1. x_tcp_ip (easy)
    it = by_skill["x_tcp_ip"][0]
    p = int(re.search(r"`/(\d+)`", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), (1 << (32 - p)) - 2, abs_tol=1e-6)
    checked += 1

    # 2. x_pointers_and_memory (easy)
    it = by_skill["x_pointers_and_memory"][0]
    sz = int(re.search(r"size (\d+) bytes", it["question_text"]).group(1))
    j, i = map(int, re.search(r"a\[(\d+)\].*a\[(\d+)\]", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), (j - i) * sz, abs_tol=1e-6)
    checked += 1

    # 3. x_numerical_aptitude (easy)
    it = by_skill["x_numerical_aptitude"][0]
    d1, d2 = map(int, re.search(r"discounts of (\d+)% and (\d+)%", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), 100.0 * (1 - (1 - d1 / 100.0) * (1 - d2 / 100.0)), abs_tol=0.001)
    checked += 1

    # 4. x_merge_lists (easy)
    it = by_skill["x_merge_lists"][0]
    m, n = map(int, re.search(r"sizes (\d+) and (\d+)", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), m + n - 1, abs_tol=1e-6)
    checked += 1

    # 5. x_memory_management (easy)
    it = by_skill["x_memory_management"][0]
    vb = int(re.search(r"(\d+)-bit virtual", it["question_text"]).group(1))
    pkb = int(re.search(r"size of (\d+) KB", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), vb - int(math.log2(pkb * 1024)), abs_tol=1e-6)
    checked += 1

    # 6. x_data_interpretation (easy)
    it = by_skill["x_data_interpretation"][0]
    d = ast.literal_eval(re.search(r"`(\{[^\}]+\})`", it["question_text"]).group(1))
    cat = re.search(r"from `([^`]+)`\?", it["question_text"]).group(1)
    assert math.isclose(_stored_answer_float(it), 100.0 * d[cat] / sum(d.values()), abs_tol=0.001)
    checked += 1

    # 7. x_concurrency_semaphores (easy)
    it = by_skill["x_concurrency_semaphores"][0]
    s0 = int(re.search(r"initialized to (\d+)", it["question_text"]).group(1))
    p_ops = int(re.search(r"After (\d+) `wait\(\)`", it["question_text"]).group(1))
    v_ops = int(re.search(r"and (\d+) `signal\(\)`", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), s0 - p_ops + v_ops, abs_tol=1e-6)
    checked += 1

    # 8. x_calculus_derivatives (easy)
    it = by_skill["x_calculus_derivatives"][0]
    a, b, c = map(int, re.search(r"(\d+)x\^3 \+ \((-?\d+)\)x\^2 \+ (\d+)x", it["question_text"]).groups())
    x0 = int(re.search(r"f'\((\d+)\)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), 3 * a * x0 * x0 + 2 * b * x0 + c, abs_tol=1e-6)
    checked += 1

    # 9. x_bst_insert_delete (easy)
    it = by_skill["x_bst_insert_delete"][0]
    n = int(re.search(r"containing (\d+) keys", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), int(math.log2(n)), abs_tol=1e-6)
    checked += 1

    # 10. x_b_tree_indexes (easy)
    it = by_skill["x_b_tree_indexes"][0]
    m = int(re.search(r"order \$m = (\d+)\$", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), m - 1, abs_tol=1e-6)
    checked += 1

    # 11. x_1d_2d_dp (easy)
    it = by_skill["x_1d_2d_dp"][0]
    n = int(re.search(r"has (\d+) steps", it["question_text"]).group(1))
    a, b = 1, 1
    for _ in range(n - 1):
        a, b = b, a + b
    assert math.isclose(_stored_answer_float(it), b, abs_tol=1e-6)
    checked += 1

    # 12. vertex_edge_connectivity (easy)
    it = by_skill["vertex_edge_connectivity"][0]
    n = int(re.search(r"K_\{(\d+)\}", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), n - 1, abs_tol=1e-6)
    checked += 1

    # 13. vertex_colouring (easy)
    it = by_skill["vertex_colouring"][0]
    n = int(re.search(r"C_\{(\d+)\}", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), 2 if n % 2 == 0 else 3, abs_tol=1e-6)
    checked += 1

    # 14. udp (easy)
    it = by_skill["udp"][0]
    tl = int(re.search(r"field of (\d+) bytes", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), tl - 8, abs_tol=1e-6)
    checked += 1

    # 15. tree_terminology (easy)
    it = by_skill["tree_terminology"][0]
    internal = int(re.search(r"has (\d+) internal", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), internal + 1, abs_tol=1e-6)
    checked += 1

    # 16. tree_from_traversals (easy)
    it = by_skill["tree_from_traversals"][0]
    pre = ast.literal_eval(re.search(r"preorder `(\[[^\]]+\])`", it["question_text"]).group(1))
    ino = ast.literal_eval(re.search(r"inorder `(\[[^\]]+\])`", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), ino.index(pre[0]), abs_tol=1e-6)
    checked += 1

    # 17. topological_sort (easy)
    it = by_skill["topological_sort"][0]
    a, b = map(int, re.search(r"one of (\d+) vertices and one of (\d+) vertices", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), math.comb(a + b, a), abs_tol=1e-6)
    checked += 1

    # 18. tokens_lexemes_patterns (medium)
    it = by_skill["tokens_lexemes_patterns"][2]
    ln = int(re.search(r"\(length (\d+)\)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), math.ceil(ln / 3), abs_tol=1e-6)
    checked += 1

    # 19. tlb (easy)
    it = by_skill["tlb"][0]
    h = float(re.search(r"hit ratio ([0-9.]+)", it["question_text"]).group(1))
    t_tlb = int(re.search(r"lookup time (\d+) ns", it["question_text"]).group(1))
    t_mem = int(re.search(r"access time (\d+) ns", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), h * (t_tlb + t_mem) + (1 - h) * (t_tlb + 2 * t_mem), abs_tol=0.001)
    checked += 1

    # 20. three_address_code (easy)
    it = by_skill["three_address_code"][0]
    expr = re.search(r"evaluate `([^`]+)`", it["question_text"]).group(1)
    ops = sum(1 for ch in expr if ch in "+-*/")
    assert math.isclose(_stored_answer_float(it), ops, abs_tol=1e-6)
    checked += 1

    assert checked == 20


def test_multiple_seeds_valid():
    for seed in range(5):
        items = generate(seed)
        assert not check_spread(items)
        assert len({it["question_text"] for it in items}) == len(items)
        for it in items:
            assert not check_item(it)
