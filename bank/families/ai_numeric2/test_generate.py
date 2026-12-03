"""Tests for the ai_numeric2 question family."""
import ast
from collections import Counter
from fractions import Fraction
import json
import math
from pathlib import Path
import re

from bank.common import band, check_item, check_spread
from bank.families.ai_numeric2.generate import SKILLS, generate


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
        assert it["family"] == "ai_numeric2"
        assert it["id"].startswith("g_ai_numeric2_")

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
    published = (Path("bank/out") / "ai_numeric2.jsonl").read_bytes()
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

    # 1. x_missing_values (easy)
    it = by_skill["x_missing_values"][0]
    raw = ast.literal_eval(re.search(r"`(\[[^\]]+\])`", it["question_text"]).group(1))
    obs = [v for v in raw if v is not None]
    assert math.isclose(_stored_answer_float(it), sum(obs) / len(obs), abs_tol=0.001)
    checked += 1

    # 2. x_hyperparameter_tuning_grid_random_bayesian (easy)
    it = by_skill["x_hyperparameter_tuning_grid_random_bayesian"][0]
    m = re.search(r"explores (\d+) learning rates, (\d+) batch sizes, and (\d+) weight-decay values using (\d+)-fold", it["question_text"])
    n1, n2, n3, f = map(int, m.groups())
    assert math.isclose(_stored_answer_float(it), n1 * n2 * n3 * f, abs_tol=1e-6)
    checked += 1

    # 3. x_gradient_descent (easy)
    it = by_skill["x_gradient_descent"][0]
    m = re.search(r"f\(x\) = (\d+)x\^2 \+ \((-?\d+)\)x.*x_0 = (\d+).*eta = ([0-9.]+)", it["question_text"])
    a, b, x0, eta = int(m.group(1)), int(m.group(2)), int(m.group(3)), float(m.group(4))
    assert math.isclose(_stored_answer_float(it), x0 - eta * (2 * a * x0 + b), abs_tol=0.001)
    checked += 1

    # 4. x_gpu_utilization (easy)
    it = by_skill["x_gpu_utilization"][0]
    m = re.search(r"performs (\d+) GFLOPs while transferring (\d+) GB", it["question_text"])
    fl, gb = int(m.group(1)), int(m.group(2))
    assert math.isclose(_stored_answer_float(it), fl / gb, abs_tol=0.001)
    checked += 1

    # 5. x_dl_frameworks_pytorch (easy)
    it = by_skill["x_dl_frameworks_pytorch"][0]
    b, c, h, w = map(int, re.search(r"shape `\((\d+), (\d+), (\d+), (\d+)\)`", it["question_text"]).groups())
    nf = int(re.search(r"\.view\((\d+), -1\)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), (b * c * h * w) // nf, abs_tol=1e-6)
    checked += 1

    # 6. x_distributed_training_ddp (easy)
    it = by_skill["x_distributed_training_ddp"][0]
    gpus = int(re.search(r"across (\d+) GPUs", it["question_text"]).group(1))
    lb = int(re.search(r"size of (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), lb * gpus, abs_tol=1e-6)
    checked += 1

    # 7. x_cross_validation (easy)
    it = by_skill["x_cross_validation"][0]
    n = int(re.search(r"dataset of (\d+) samples", it["question_text"]).group(1))
    k = int(re.search(r"with (\d+)-fold", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), n * (k - 1) // k, abs_tol=1e-6)
    checked += 1

    # 8. x_collaborative_filtering (easy)
    it = by_skill["x_collaborative_filtering"][0]
    u = ast.literal_eval(re.search(r"u = (\[[^\]]+\])", it["question_text"]).group(1))
    v = ast.literal_eval(re.search(r"v = (\[[^\]]+\])", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), sum(a * b for a, b in zip(u, v)), abs_tol=1e-6)
    checked += 1

    # 9. x_cnns_convolutions (easy)
    it = by_skill["x_cnns_convolutions"][0]
    n = int(re.search(r"length (\d+)", it["question_text"]).group(1))
    k = int(re.search(r"width (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), n - k + 1, abs_tol=1e-6)
    checked += 1

    # 10. x_bias_detection (easy)
    it = by_skill["x_bias_detection"][0]
    p1 = float(re.search(r"A\)= ([0-9.]+)", it["question_text"]).group(1))
    p0 = float(re.search(r"B\)= ([0-9.]+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), abs(p1 - p0), abs_tol=0.001)
    checked += 1

    # 11. word_embeddings (easy)
    it = by_skill["word_embeddings"][0]
    d = int(re.search(r"d = (\d+)", it["question_text"]).group(1))
    v = int(re.search(r"\|V\| = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), v * d, abs_tol=1e-6)
    checked += 1

    # 12. weight_penalties (easy)
    it = by_skill["weight_penalties"][0]
    w = ast.literal_eval(re.search(r"w = (\[[^\]]+\])", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), sum(abs(x) for x in w), abs_tol=1e-6)
    checked += 1

    # 13. vanishing_exploding_gradients (easy)
    it = by_skill["vanishing_exploding_gradients"][0]
    ni = int(re.search(r"n_\{\\text\{in\}\} = (\d+)", it["question_text"]).group(1))
    no = int(re.search(r"n_\{\\text\{out\}\} = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), math.sqrt(6.0 / (ni + no)), abs_tol=0.001)
    checked += 1

    # 14. ts_feature_windows (easy)
    it = by_skill["ts_feature_windows"][0]
    t_len = int(re.search(r"has (\d+) observations", it["question_text"]).group(1))
    w = int(re.search(r"W = (\d+)", it["question_text"]).group(1))
    h = int(re.search(r"H = (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), t_len - w - h + 1, abs_tol=1e-6)
    checked += 1

    # 15. tokenization_bpe (easy)
    it = by_skill["tokenization_bpe"][0]
    v0 = int(re.search(r"starts with (\d+) base", it["question_text"]).group(1))
    merges = int(re.search(r"performs (\d+) merge", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), v0 + merges, abs_tol=1e-6)
    checked += 1

    # 16. tfidf_vectors (easy)
    it = by_skill["tfidf_vectors"][0]
    dl = int(re.search(r"contains (\d+) total tokens", it["question_text"]).group(1))
    cnt = int(re.search(r"appears (\d+) times", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), cnt / dl, abs_tol=0.001)
    checked += 1

    # 17. text_classification_methods (easy)
    it = by_skill["text_classification_methods"][0]
    tot_c = int(re.search(r"has (\d+) total word", it["question_text"]).group(1))
    vocab = int(re.search(r"\|V\| = (\d+)", it["question_text"]).group(1))
    c_wc = int(re.search(r"appears (\d+) times", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), (c_wc + 1) / (tot_c + vocab), abs_tol=0.001)
    checked += 1

    # 18. split_criteria (easy)
    it = by_skill["split_criteria"][0]
    counts = ast.literal_eval(re.search(r"`(\[[^\]]+\])`", it["question_text"]).group(1))
    tot = sum(counts)
    gini = 1.0 - sum((c / tot) ** 2 for c in counts)
    assert math.isclose(_stored_answer_float(it), gini, abs_tol=0.001)
    checked += 1

    # 19. spark_sql_dataframes (easy)
    it = by_skill["spark_sql_dataframes"][0]
    vals = ast.literal_eval(re.search(r"x = (\[[^\]]+\])", it["question_text"]).group(1))
    thresh = int(re.search(r"df\.x > (\d+)", it["question_text"]).group(1))
    assert math.isclose(_stored_answer_float(it), sum(1 for v in vals if v > thresh), abs_tol=1e-6)
    checked += 1

    # 20. span_linear_independence (easy)
    it = by_skill["span_linear_independence"][0]
    m = re.search(r"u = \((\d+), (\d+)\)\^T\$ and \$v = \((\d+), (\d+)\)\^T", it["question_text"])
    a, b, c, d = map(int, m.groups())
    assert math.isclose(_stored_answer_float(it), a * d - b * c, abs_tol=1e-6)
    checked += 1

    assert checked == 20


def test_multiple_seeds_valid():
    for seed in range(5):
        items = generate(seed)
        assert not check_spread(items)
        assert len({it["question_text"] for it in items}) == len(items)
        for it in items:
            assert not check_item(it)
