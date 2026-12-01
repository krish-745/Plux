"""Tests for the ai_numeric question family."""
import ast
from collections import Counter
from fractions import Fraction
import json
import math
from pathlib import Path
import re

from bank.common import band, check_item, check_spread
from bank.families.ai_numeric.generate import SKILLS, generate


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
        assert it["family"] == "ai_numeric"
        assert it["id"].startswith("g_ai_numeric_")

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
    published = (Path("bank/out") / "ai_numeric.jsonl").read_bytes()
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
    """Independently parse stems and re-solve 20 items (one per skill) without calling _build_item."""
    items = generate(0)
    by_skill = {}
    for it in items:
        sk = it["tests"][0]["skill"]
        by_skill.setdefault(sk, []).append(it)

    checked = 0

    # 1. x_self_attention (easy: d_model / h)
    it = by_skill["x_self_attention"][0]
    d_model = int(re.search(r"d_\{\\text\{model\}\} = (\d+)", it["question_text"]).group(1))
    h = int(re.search(r"h = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), d_model / h, abs_tol=1e-6)
    checked += 1

    # 2. x_precision_recall (easy)
    it = by_skill["x_precision_recall"][0]
    tp = int(re.search(r"TP = (\d+)", it["question_text"]).group(1))
    fp = int(re.search(r"FP = (\d+)", it["question_text"]).group(1))
    fn = int(re.search(r"FN = (\d+)", it["question_text"]).group(1))
    expected = tp / (tp + fp) if "precision" in it["question_text"].lower() else tp / (tp + fn)
    assert math.isclose(_stored_answer_float(it), expected, abs_tol=0.001)
    checked += 1

    # 3. stochastic_gradient_descent (easy)
    it = by_skill["stochastic_gradient_descent"][0]
    w0 = int(re.search(r"w_0 = (-?\d+)", it["question_text"]).group(1))
    grad = int(re.search(r"L\(w_0\) = (-?\d+)", it["question_text"]).group(1))
    eta = float(re.search(r"eta = ([0-9.]+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), w0 - eta * grad, abs_tol=0.001)
    checked += 1

    # 4. prior_likelihood_posterior (easy)
    it = by_skill["prior_likelihood_posterior"][0]
    prior = float(re.search(r"P\(H\) = ([0-9.]+)", it["question_text"]).group(1))
    l1 = float(re.search(r"P\(E \\mid H\) = ([0-9.]+)", it["question_text"]).group(1))
    l2 = float(re.search(r"P\(E \\mid \\neg H\) = ([0-9.]+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), prior * l1 + (1 - prior) * l2, abs_tol=0.001)
    checked += 1

    # 5. model_selection_criteria (medium: AIC)
    it = by_skill["model_selection_criteria"][2]
    k = int(re.search(r"k = (\d+)", it["question_text"]).group(1))
    ell = int(re.search(r"\\ell = (-?\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), 2 * k - 2 * ell, abs_tol=1e-6)
    checked += 1

    # 6. loss_functions (easy: MSE)
    it = by_skill["loss_functions"][0]
    y = ast.literal_eval(re.search(r"y = (\[[^\]]+\])", it["question_text"]).group(1))
    yhat = ast.literal_eval(re.search(r"hat\{y\} = (\[[^\]]+\])", it["question_text"]).group(1))
    mse = sum((a - b) ** 2 for a, b in zip(y, yhat)) / len(y)
    assert math.isclose(_stored_answer_float(it), mse, abs_tol=0.001)
    checked += 1

    # 7. dav_simple_regression (easy: residual)
    it = by_skill["dav_simple_regression"][0]
    m_line = re.search(r"hat\{y\} = (\d+) \+ (\d+)x", it["question_text"])
    b0, b1 = int(m_line.group(1)), int(m_line.group(2))
    m_pt = re.search(r"\(x, y\) = \((\d+), (-?\d+)\)", it["question_text"])
    x0, y0 = int(m_pt.group(1)), int(m_pt.group(2))
    assert math.isclose(_stored_answer_float(it), y0 - (b0 + b1 * x0), abs_tol=1e-6)
    checked += 1

    # 8. dav_multiple_regression (easy)
    it = by_skill["dav_multiple_regression"][0]
    m = re.search(r"hat\{y\} = (-?\d+) \+ (-?\d+)x_1 \+ \((-?\d+)\)x_2", it["question_text"])
    b0, b1, b2 = int(m.group(1)), int(m.group(2)), int(m.group(3))
    x1 = int(re.search(r"x_1 = (-?\d+)", it["question_text"]).group(1))
    x2 = int(re.search(r"x_2 = (-?\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), b0 + b1 * x1 + b2 * x2, abs_tol=1e-6)
    checked += 1

    # 9. dav_logistic_regression (easy: odds)
    it = by_skill["dav_logistic_regression"][0]
    p = float(re.search(r"p = ([0-9.]+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), p / (1 - p), abs_tol=0.001)
    checked += 1

    # 10. dav_evaluation (easy: accuracy)
    it = by_skill["dav_evaluation"][0]
    tp = int(re.search(r"TP = (\d+)", it["question_text"]).group(1))
    tn = int(re.search(r"TN = (\d+)", it["question_text"]).group(1))
    fp = int(re.search(r"FP = (\d+)", it["question_text"]).group(1))
    fn = int(re.search(r"FN = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), (tp + tn) / (tp + tn + fp + fn), abs_tol=0.001)
    checked += 1

    # 11. dav_decision_trees (easy: Gini)
    it = by_skill["dav_decision_trees"][0]
    m = re.search(r"contains (\d+) class-0 examples and (\d+) class-1", it["question_text"])
    c0, c1 = int(m.group(1)), int(m.group(2))
    tot = c0 + c1
    gini = 1 - (c0 / tot) ** 2 - (c1 / tot) ** 2
    assert math.isclose(_stored_answer_float(it), gini, abs_tol=0.001)
    checked += 1

    # 12. da_numpy_pandas (easy: slice sum)
    it = by_skill["da_numpy_pandas"][0]
    arr = ast.literal_eval(re.search(r"np\.array\((\[[^\]]+\])\)", it["question_text"]).group(1))
    m = re.search(r"a\[(\d+):(\d+):(\d+)\]", it["question_text"])
    s0, s1, st = int(m.group(1)), int(m.group(2)), int(m.group(3))
    assert math.isclose(_stored_answer_float(it), sum(arr[s0:s1:st]), abs_tol=1e-6)
    checked += 1

    # 13. activation_functions (easy: Leaky ReLU)
    it = by_skill["activation_functions"][0]
    x = float(re.search(r"for \$x = (-?[0-9.]+)\$", it["question_text"]).group(1))
    alpha = float(re.search(r"alpha = ([0-9.]+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), max(alpha * x, x), abs_tol=0.001)
    checked += 1

    # 14. x_tensorflow_keras (easy: Dense params)
    it = by_skill["x_tensorflow_keras"][0]
    units = int(re.search(r"Dense\((\d+),", it["question_text"]).group(1))
    d_in = int(re.search(r"\(batch_size, (\d+)\)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), (d_in + 1) * units, abs_tol=1e-6)
    checked += 1

    # 15. x_recommender_systems_ranking (easy: Precision@4)
    it = by_skill["x_recommender_systems_ranking"][0]
    rels = ast.literal_eval(re.search(r"labels `(\[[^\]]+\])`", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), sum(rels[:4]) / 4.0, abs_tol=0.001)
    checked += 1

    # 16. x_python_for_ml_pandas (easy: filter count)
    it = by_skill["x_python_for_ml_pandas"][0]
    vals = ast.literal_eval(re.search(r"score = (\[[^\]]+\])", it["question_text"]).group(1))
    thresh = int(re.search(r"score'\] >= (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), sum(1 for v in vals if v >= thresh), abs_tol=1e-6)
    checked += 1

    # 17. least_squares_normal_equation (easy: x^T x)
    it = by_skill["least_squares_normal_equation"][0]
    xs = ast.literal_eval(re.search(r"x = (\[[^\]]+\])\^T", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), sum(x * x for x in xs), abs_tol=1e-6)
    checked += 1

    # 18. llm_finetuning (easy: effective batch size)
    it = by_skill["llm_finetuning"][0]
    mb = int(re.search(r"micro-batch size (\d+)", it["question_text"]).group(1))
    ga = int(re.search(r"(\d+) gradient accumulation", it["question_text"]).group(1))
    gpus = int(re.search(r"and (\d+) GPUs", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), mb * ga * gpus, abs_tol=1e-6)
    checked += 1

    # 19. python_basics (easy: list comprehension)
    it = by_skill["python_basics"][0]
    nums = ast.literal_eval(re.search(r"nums = (\[[^\]]+\])", it["question_text"]).group(1))
    mult = int(re.search(r"x \* (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), sum(x * mult for x in nums if x % 2 == 0), abs_tol=1e-6)
    checked += 1

    # 20. recursion_base_and_recursive_case (easy: recursive sum)
    it = by_skill["recursion_base_and_recursive_case"][0]
    n = int(re.search(r"f\((\d+)\)", it["question_text"]).group(1))
    base = int(re.search(r"return (\d+)\n", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), base + sum(range(2, n + 1)), abs_tol=1e-6)
    checked += 1

    assert checked == 20


def test_multiple_seeds_valid():
    for seed in range(5):
        items = generate(seed)
        assert not check_spread(items)
        assert len({it["question_text"] for it in items}) == len(items)
        for it in items:
            assert not check_item(it)
