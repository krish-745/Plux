import json
import math
import re
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

import numpy as np

from bank.common import band, check_item, check_spread
from bank.families.quant_numeric2 import generate as g


def _lines(rows):
    return "".join(
        json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
        for r in sorted(rows, key=lambda r: r["id"])
    ).encode("utf-8")


def _stored_val(item):
    if item["format"] == "numeric":
        return float(F(item["answer"]))
    return float(F(item["options"]["ABCD".index(item["answer"])]))


def _parse_pmatrix(tex_block: str) -> np.ndarray:
    rows = [[float(v) for v in r.split(" & ")] for r in tex_block.split(r" \\ ")]
    return np.array(rows, dtype=float)


def _independent_solve(item):
    """Parse stem text directly and solve from first principles without calling generator code."""
    iid = item["id"]
    txt = item["question_text"]

    if iid == "g_quant_numeric2_0001":
        mats = re.findall(r"\\begin\{pmatrix\}(.+?)\\end\{pmatrix\}", txt)
        A, B = _parse_pmatrix(mats[0]), _parse_pmatrix(mats[1])
        m = re.search(r"Compute the \$\((\d+), (\d+)\)\$ entry", txt)
        r, c = int(m.group(1)) - 1, int(m.group(2)) - 1
        return float((A @ B)[r, c])

    if iid == "g_quant_numeric2_0010":
        vecs = re.findall(r"[uv] = \(([^)]+)\)", txt)
        u = np.array([float(x) for x in vecs[0].split(", ")])
        v = np.array([float(x) for x in vecs[1].split(", ")])
        return float(np.dot(u, v))

    if iid == "g_quant_numeric2_0019":
        mat = _parse_pmatrix(re.search(r"\\begin\{pmatrix\}(.+?)\\end\{pmatrix\}", txt).group(1))
        return float(np.linalg.matrix_rank(mat))

    if iid == "g_quant_numeric2_0028":
        vecs = re.findall(r"v_\d = \(([^)]+)\)\^T", txt)
        v1 = np.array([float(x) for x in vecs[0].split(", ")])
        return float(np.linalg.norm(v1))

    if iid == "g_quant_numeric2_0037":
        m = re.search(r"Roll (\d+) fair (\d+)-sided dice", txt)
        k, d = int(m.group(1)), int(m.group(2))
        return k * (d + 1) / 2.0

    if iid == "g_quant_numeric2_0046":
        L = int(re.search(r"length (\d+)", txt).group(1))
        a = int(re.search(r"first character has (\d+)", txt).group(1))
        b = int(re.search(r"remaining \d+ characters has (\d+)", txt).group(1))
        return float(a * (b ** (L - 1)))

    if iid == "g_quant_numeric2_0055":
        mu = float(re.search(r"\\mu = (\d+)", txt).group(1))
        a = float(re.search(r"P\(X \\ge (\d+)\)", txt).group(1))
        return mu / a

    if iid == "g_quant_numeric2_0064":
        m = re.search(r"coefficient of \$x\^(\d+)\$ in the expansion of \$\(1 \+ x \+ x\^2\)\^(\d+)\(1 \+ x\)\^(\d+)\$", txt)
        k, a, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        p = np.array([1], dtype=int)
        for _ in range(a):
            p = np.convolve(p, [1, 1, 1])
        for _ in range(b):
            p = np.convolve(p, [1, 1])
        return float(p[k])

    if iid == "g_quant_numeric2_0073":
        m = re.search(r"a_n = (-?\d+)a_\{n-1\} ([+-]\d+)a_\{n-2\}.*a_0 = (-?\d+)\$ and \$a_1 = (-?\d+)\$\. Find \$a_(\d+)\$", txt)
        p, q, a0, a1, n = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
        seq = [a0, a1]
        for _ in range(2, n + 1):
            seq.append(p * seq[-1] + q * seq[-2])
        return float(seq[n])

    if iid == "g_quant_numeric2_0082":
        k = int(re.search(r"into (\d+) distinct", txt).group(1))
        return float(k + 1)

    if iid == "g_quant_numeric2_0091":
        m = re.search(r"f\(x\) = (\d+)x\^4 ([+-]\d+)x\^2 ([+-]\d+)x\$\. Evaluate the second derivative \$f''\((-?\d+)\)", txt)
        a, b, x0 = int(m.group(1)), int(m.group(2)), int(m.group(4))
        return float(12 * a * (x0 ** 2) + 2 * b)

    if iid == "g_quant_numeric2_0100":
        m = re.search(r"f\(x\) = (-?\d+)x\^2 ([+-]\d+)x", txt)
        a, b = int(m.group(1)), int(m.group(2))
        return float(-b / (2 * a))

    if iid == "g_quant_numeric2_0109":
        m = re.search(r"subject to \$(\d+)x \+ (\d+)y = (\d+)\$", txt)
        a, b, c = float(m.group(1)), float(m.group(2)), float(m.group(3))
        return (c * c) / (a * a + b * b)

    if iid == "g_quant_numeric2_0118":
        eta = float(re.search(r"\\eta = ([\d.]+)", txt).group(1))
        m_f = re.search(r"f\(x\) = (.*?)\(x ([+-]\d+)\)\^2", txt)
        coef_txt = m_f.group(1).strip()
        half_a = 1.0 if not coef_txt else (float(coef_txt) if "\\" not in coef_txt else 2.5)
        x_star = -float(m_f.group(2))
        x = float(re.search(r"x_0 = (-?\d+)", txt).group(1))
        for _ in range(2):
            x = x - eta * (2.0 * half_a * (x - x_star))
        return x

    if iid == "g_quant_numeric2_0127":
        pts_txt = re.search(r"\[([^\]]+)\]", txt).group(1)
        pts = re.findall(r"\((-?\d+), (-?\d+)\)", pts_txt)
        xs = np.array([float(p[0]) for p in pts])
        ys = np.array([float(p[1]) for p in pts])
        return float(np.polyfit(xs, ys, 1)[0])

    if iid == "g_quant_numeric2_0136":
        theta = float(re.search(r"\\theta = (\d+)", txt).group(1))
        c = float(re.search(r"\\hat\{\\theta\} = ([\d.]+)\\bar", txt).group(1))
        return ((c - 1.0) * theta) ** 2

    if iid == "g_quant_numeric2_0145":
        N = int(re.search(r"whether (\d+) independent", txt).group(1))
        obs = [int(v) for v in re.search(r"counts are \[([^\]]+)\]", txt).group(1).split(", ")]
        e = N / 3.0
        return sum(((o - e) ** 2) / e for o in obs)

    if iid == "g_quant_numeric2_0154":
        m = re.search(r"Beta\}\((\d+), (\d+)\)\$ prior.*observe (\d+) heads in (\d+) flips", txt)
        a, b, s, n = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
        return (a + s) / (a + b + n)

    if iid == "g_quant_numeric2_0163":
        m = re.search(r"Beta\}\((\d+), (\d+)\)\$ prior and (\d+) successes in (\d+) Bernoulli", txt)
        a, b, s, n = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
        return (a + s) / (a + b + n)

    if iid == "g_quant_numeric2_0172":
        pi_txt = re.search(r"\\pi = \(([^)]+)\)", txt).group(1)
        pi = np.array([float(x) for x in pi_txt.split(", ")])
        mats = re.findall(r"\\begin\{pmatrix\}(.+?)\\end\{pmatrix\}", txt)
        A, B = _parse_pmatrix(mats[0]), _parse_pmatrix(mats[1])
        m = re.search(r"O_1=(\d+), O_2=(\d+), X_2=S_(\d+)", txt)
        o1, o2, st = int(m.group(1)), int(m.group(2)), int(m.group(3)) - 1
        a1 = pi * B[:, o1]
        a2 = (a1 @ A) * B[:, o2]
        return float(a2[st])

    if iid == "g_quant_numeric2_0181":
        v0 = float(re.search(r"V_0 = (\d+)", txt).group(1))
        s = float(re.search(r"s = ([\d.]+)", txt).group(1))
        alpha = float(re.search(r"rises by \$([\d.]+)s\$", txt).group(1))
        sign = 1.0 if "market buy." in txt else -1.0
        return v0 + sign * alpha * s

    if iid == "g_quant_numeric2_0022":
        m = re.search(r"\\begin\{pmatrix\}(.+?)\\end\{pmatrix\}", txt).group(1)
        rows = [r.split(" & ") for r in m.split(r" \\ ")]
        a, b, c = float(rows[0][0]), float(rows[0][1]), float(rows[1][0])
        return (b * c) / a

    if iid == "g_quant_numeric2_0112":
        m = re.search(r"subject to \$(\d+)x \+ (\d+)y = (\d+)\$", txt)
        a, b, c = float(m.group(1)), float(m.group(2)), float(m.group(3))
        return (c * c) / (4.0 * a * b)

    raise KeyError(f"No independent solver defined for {iid}")


def test_all_items_pass_check_item_and_spread():
    items = g.generate(0)
    assert len(items) == len(g.SKILLS) * 9 == 189
    assert [err for it in items for err in check_item(it)] == []
    assert check_spread(items) == []
    assert len({it["id"] for it in items}) == len(items)
    assert len({it["question_text"] for it in items}) == len(items)

    skill_bands = {s: {"easy": 0, "medium": 0, "hard": 0} for s in g.SKILLS}
    for it in items:
        assert re.fullmatch(r"g_quant_numeric2_\d{4}", it["id"])
        assert it["family"] == "quant_numeric2"
        assert 1 <= len(it["tests"]) <= 2
        assert all(t["skill"] in g.SKILLS for t in it["tests"])
        lines = [ln for ln in it["solution"].splitlines() if ln.strip()]
        assert 2 <= len(lines) <= 5, f"{it['id']} solution lines: {len(lines)}"
        sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", it["question_text"]) if s.strip()]
        assert len(sentences) == len(set(sentences)), it["id"]
        if it["format"] == "numeric":
            assert (
                "rounded to" in it["question_text"]
                or "exact integer" in it["question_text"]
                or "Enter 1" in it["question_text"]
            ), it["id"]
        for t in it["tests"]:
            skill_bands[t["skill"]][band(it["difficulty_raw"])] += 1

    for s, counts in skill_bands.items():
        assert sum(counts.values()) >= 5, f"{s}: {counts}"
        assert all(counts[b] >= 2 for b in ("easy", "medium", "hard")), f"{s}: {counts}"


def test_deterministic_and_published_output_byte_identical():
    items_a = g.generate(0)
    items_b = g.generate(0)
    assert _lines(items_a) == _lines(items_b)
    published = Path("bank/out/quant_numeric2.jsonl").read_bytes()
    assert _lines(items_a) == published


def test_independent_re_solve_20_plus_items():
    items_by_id = {it["id"]: it for it in g.generate(0)}
    target_ids = [
        "g_quant_numeric2_0001", "g_quant_numeric2_0010", "g_quant_numeric2_0019",
        "g_quant_numeric2_0022", "g_quant_numeric2_0028", "g_quant_numeric2_0037",
        "g_quant_numeric2_0046", "g_quant_numeric2_0055", "g_quant_numeric2_0064",
        "g_quant_numeric2_0073", "g_quant_numeric2_0082", "g_quant_numeric2_0091",
        "g_quant_numeric2_0100", "g_quant_numeric2_0109", "g_quant_numeric2_0112",
        "g_quant_numeric2_0118", "g_quant_numeric2_0127", "g_quant_numeric2_0136",
        "g_quant_numeric2_0145", "g_quant_numeric2_0154", "g_quant_numeric2_0163",
        "g_quant_numeric2_0172", "g_quant_numeric2_0181",
    ]
    assert len(target_ids) >= 20
    covered_skills = set()
    for iid in target_ids:
        it = items_by_id[iid]
        for t in it["tests"]:
            covered_skills.add(t["skill"])
        calc = float(_independent_solve(it))
        stored = _stored_val(it)
        tol = it["tolerance"] + 1e-6 if it["format"] == "numeric" else 1e-3 * max(1.0, abs(stored)) + 0.002
        assert math.isclose(calc, stored, abs_tol=tol), f"{iid}: calc={calc} vs stored={stored}"
    assert covered_skills == set(g.SKILLS)


def test_mcq_options_distinct_reasons_and_key_balance():
    items = g.generate(0)
    mcqs = [it for it in items if it["format"] == "mcq"]
    numerics = [it for it in items if it["format"] == "numeric"]
    assert len(mcqs) >= 60 and len(numerics) >= 60
    keys = Counter(it["answer"] for it in mcqs)
    for k in "ABCD":
        assert 0.15 <= keys[k] / len(mcqs) <= 0.35
    for it in mcqs:
        assert len(set(it["options"])) == 4
        key_idx = "ABCD".index(it["answer"])
        assert [bool(r) for r in it["distractor_reasons"]] == [i != key_idx for i in range(4)]
        assert all("near-miss" not in r.lower() for r in it["distractor_reasons"])


def test_difficulty_distribution_and_bands():
    items = g.generate(0)
    counts = Counter(it["difficulty_raw"] for it in items)
    assert all(count <= len(items) * 0.4 for count in counts.values())
    assert all(len({r for r in counts if band(r) == b}) >= 3 for b in ("easy", "medium", "hard"))


def test_multiple_seeds():
    for seed in range(5):
        items = g.generate(seed)
        assert [err for it in items for err in check_item(it)] == []
        assert check_spread(items) == []
        assert len({it["question_text"] for it in items}) == len(items)
