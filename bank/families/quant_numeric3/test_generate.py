"""Tests for the quant_numeric3 question family."""
import ast
from collections import Counter
from fractions import Fraction
import json
import math
from pathlib import Path
import re

from bank.common import band, check_item, check_spread
from bank.families.quant_numeric3.generate import SKILLS, generate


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
        assert it["family"] == "quant_numeric3"
        assert it["id"].startswith("g_quant_numeric3_")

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
    published = (Path("bank/out") / "quant_numeric3.jsonl").read_bytes()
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

    # 1. uniform_exponential (easy)
    it = by_skill["uniform_exponential"][0]
    a, b = map(int, re.search(r"Uniform\}\((\d+), (\d+)\)", it["question_text"]).groups())
    c = int(re.search(r"X \\le (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), (c - a) / (b - a), abs_tol=0.001)
    checked += 1

    # 2. sampling_distributions (easy)
    it = by_skill["sampling_distributions"][0]
    sigma = int(re.search(r"sigma = (\d+)", it["question_text"]).group(1))
    n = int(re.search(r"n = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), sigma / math.sqrt(n), abs_tol=0.001)
    checked += 1

    # 3. poisson_distribution (easy)
    it = by_skill["poisson_distribution"][0]
    lam = float(re.search(r"lambda = ([0-9.]+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), lam * math.exp(-lam), abs_tol=0.001)
    checked += 1

    # 4. point_estimation_unbiased (easy)
    it = by_skill["point_estimation_unbiased"][0]
    n = int(re.search(r"n = (\d+)", it["question_text"]).group(1))
    s2 = int(re.search(r"sigma\^2 = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), -s2 / n, abs_tol=0.001)
    checked += 1

    # 5. pmf_pdf (easy)
    it = by_skill["pmf_pdf"][0]
    m = int(re.search(r"\\dots, (\d+)\\\}", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), 2.0 / (m * (m + 1)), abs_tol=0.001)
    checked += 1

    # 6. normal_distribution (easy)
    it = by_skill["normal_distribution"][0]
    vx = int(re.search(r"N\(1, (\d+)\)", it["question_text"]).group(1))
    vy = int(re.search(r"N\(2, (\d+)\)", it["question_text"]).group(1))
    a, b = map(int, re.search(r"Var\}\((-?\d+)X \+ \((-?\d+)\)Y\)", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), a * a * vx + b * b * vy, abs_tol=1e-6)
    checked += 1

    # 7. expectation_variance (easy)
    it = by_skill["expectation_variance"][0]
    vx = int(re.search(r"Var\}\(X\) = (\d+)", it["question_text"]).group(1))
    a = int(re.search(r"Var\}\((-?\d+)X", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), a * a * vx, abs_tol=1e-6)
    checked += 1

    # 8. eigenvalues_eigenvectors (easy)
    it = by_skill["eigenvalues_eigenvectors"][0]
    a, b, c, d = map(int, re.search(r"bmatrix\} (\d+) & (\d+) \\\\ (\d+) & (\d+)", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), a * d - b * c, abs_tol=1e-6)
    checked += 1

    # 9. central_limit_theorem (easy)
    it = by_skill["central_limit_theorem"][0]
    n = int(re.search(r"X_\{(\d+)\}", it["question_text"]).group(1))
    var = int(re.search(r"variance (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), n * var, abs_tol=1e-6)
    checked += 1

    # 10. cdf (easy)
    it = by_skill["cdf"][0]
    b = int(re.search(r"\[0, (\d+)\]", it["question_text"]).group(1))
    x1, x2 = map(int, re.search(r"P\((\d+) < X \\le (\d+)\)", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), (x2 / b) ** 2 - (x1 / b) ** 2, abs_tol=0.001)
    checked += 1

    # 11. x_sliding_window (easy)
    it = by_skill["x_sliding_window"][0]
    arr = ast.literal_eval(re.search(r"`(\[[^\]]+\])`", it["question_text"]).group(1))
    k = int(re.search(r"k = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), max(sum(arr[i : i + k]) for i in range(len(arr) - k + 1)), abs_tol=1e-6)
    checked += 1

    # 12. x_recursion_and_backtracking_permutations (easy)
    it = by_skill["x_recursion_and_backtracking_permutations"][0]
    k = int(re.search(r"length (\d+)", it["question_text"]).group(1))
    n = int(re.search(r"from (\d+) distinct", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), math.perm(n, k), abs_tol=1e-6)
    checked += 1

    # 13. x_partial_derivatives (easy)
    it = by_skill["x_partial_derivatives"][0]
    a, b, c = map(int, re.search(r"f\(x, y\) = (\d+)x\^2 y \+ (\d+)y\^3 \+ (\d+)x", it["question_text"]).groups())
    x0, y0 = map(int, re.search(r"\(x, y\) = \((\d+), (\d+)\)", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), 2 * a * x0 * y0 + c, abs_tol=1e-6)
    checked += 1

    # 14. x_frequency_counting (easy)
    it = by_skill["x_frequency_counting"][0]
    vals = ast.literal_eval(re.search(r"`(\[[^\]]+\])`", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), max(vals.count(x) for x in set(vals)), abs_tol=1e-6)
    checked += 1

    # 15. x_calculus_gradients (easy)
    it = by_skill["x_calculus_gradients"][0]
    a, b = map(int, re.search(r"(\d+)x\^2 \+ (\d+)y\^2", it["question_text"]).groups())
    x0, y0 = map(int, re.search(r"nabla f\((\d+), (\d+)\)", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), (2 * a * x0) ** 2 + (2 * b * y0) ** 2, abs_tol=1e-6)
    checked += 1

    # 16. x_bias_variance_trade_off (easy)
    it = by_skill["x_bias_variance_trade_off"][0]
    bias = float(re.search(r"bias ([0-9.]+)", it["question_text"]).group(1))
    var = float(re.search(r"variance ([0-9.]+)", it["question_text"]).group(1))
    noise = float(re.search(r"sigma\^2 = ([0-9.]+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), bias ** 2 + var + noise, abs_tol=0.001)
    checked += 1

    # 17. taylor_two_var (easy)
    it = by_skill["taylor_two_var"][0]
    f0 = int(re.search(r"f = (-?\d+)", it["question_text"]).group(1))
    fx = int(re.search(r"f_x = (-?\d+)", it["question_text"]).group(1))
    fy = int(re.search(r"f_y = (-?\d+)", it["question_text"]).group(1))
    dx, dy = map(float, re.search(r"x_0 \+ ([0-9.]+), y_0 \+ ([0-9.]+)", it["question_text"]).groups())
    assert math.isclose(_stored_answer_float(it), f0 + fx * dx + fy * dy, abs_tol=0.001)
    checked += 1

    # 18. step_counting (easy)
    it = by_skill["step_counting"][0]
    n = int(re.search(r"range\((\d+)\)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), n * (n + 1) // 2, abs_tol=1e-6)
    checked += 1

    # 19. statistical_outliers (easy)
    it = by_skill["statistical_outliers"][0]
    q1 = int(re.search(r"Q_1 = (\d+)", it["question_text"]).group(1))
    q3 = int(re.search(r"Q_3 = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), q3 + 1.5 * (q3 - q1), abs_tol=0.001)
    checked += 1

    # 20. orthogonal_subspaces_projection (easy)
    it = by_skill["orthogonal_subspaces_projection"][0]
    u = ast.literal_eval(re.search(r"u = (\[[^\]]+\])", it["question_text"]).group(1))
    v = ast.literal_eval(re.search(r"v = (\[[^\]]+\])", it["question_text"]).group(1))
    dot = sum(a * b for a, b in zip(u, v))
    norm_v = math.sqrt(sum(b * b for b in v))
    assert math.isclose(_stored_answer_float(it), dot / norm_v, abs_tol=0.001)
    checked += 1

    assert checked == 20


def test_multiple_seeds_valid():
    for seed in (*range(5), 353):
        items = generate(seed)
        assert not check_spread(items)
        assert len({it["question_text"] for it in items}) == len(items)
        for it in items:
            assert not check_item(it)
