import json
import math
import re
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

import numpy as np

from bank.common import band, check_item, check_spread
from bank.families.quant_numeric import generate as g


def _lines(rows):
    return "".join(
        json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
        for r in sorted(rows, key=lambda r: r["id"])
    ).encode("utf-8")


def _stored_val(item):
    if item["format"] == "numeric":
        return float(F(item["answer"]))
    return float(F(item["options"]["ABCD".index(item["answer"])]))


def _independent_solve(item):
    """Parse stem text directly and solve from first principles without calling generator templates."""
    iid = item["id"]
    txt = item["question_text"]

    if iid == "g_quant_numeric_0001":
        m = re.search(r"coefficient of \$x\^(\d+)\$ in the expansion of \$\(x \+ (\d+)\)\^(\d+)\$", txt)
        k, c, n = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return math.comb(n, k) * (c ** (n - k))

    if iid == "g_quant_numeric_0010":
        m = re.search(r"n=(\d+), p=([\d.]+)\).*P\(X = (\d+)\)", txt)
        n, p, k = int(m.group(1)), float(m.group(2)), int(m.group(3))
        return math.comb(n, k) * (p ** k) * ((1.0 - p) ** (n - k))

    if iid == "g_quant_numeric_0011":
        mu = float(re.search(r"mean \$(\d+)\$", txt).group(1))
        sd = float(re.search(r"standard deviation \$(\d+)\$", txt).group(1))
        x = float(re.search(r"P\(X > ([\d.]+)\)", txt).group(1))
        z = (x - mu) / sd
        return 1.0 - 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))

    if iid == "g_quant_numeric_0019":
        n = float(re.search(r"n = (\d+)", txt).group(1))
        xbar = float(re.search(r"\\bar\{x\} = (\d+)", txt).group(1))
        sigma = float(re.search(r"\\sigma = (\d+)", txt).group(1))
        z_star = float(re.search(r"z\^\* = ([\d.]+)", txt).group(1))
        return xbar + z_star * sigma / math.sqrt(n)

    if iid == "g_quant_numeric_0023":
        arr = np.array([float(x) for x in re.search(r"\[([^\]]+)\]", txt).group(1).split(", ")])
        t_star = float(re.search(r"t\^\* = ([\d.]+)", txt).group(1))
        return float(np.mean(arr) + t_star * np.std(arr, ddof=1) / np.sqrt(len(arr)))

    if iid == "g_quant_numeric_0028":
        n = float(re.search(r"n = (\d+)", txt).group(1))
        xbar = float(re.search(r"\\bar\{x\} = ([\d.]+)", txt).group(1))
        sigma = float(re.search(r"\\sigma = (\d+)", txt).group(1))
        mu0 = float(re.search(r"\\mu = (\d+)", txt).group(1))
        return (xbar - mu0) / (sigma / math.sqrt(n))

    if iid == "g_quant_numeric_0032":
        mu0 = float(re.search(r"\\mu = (\d+)", txt).group(1))
        n = float(re.search(r"n = (\d+)", txt).group(1))
        sigma = float(re.search(r"\\sigma = (\d+)", txt).group(1))
        za = float(re.search(r"z_\{0\.05\} = ([\d.]+)", txt).group(1))
        return mu0 + za * sigma / math.sqrt(n)

    if iid == "g_quant_numeric_0037":
        phi_val = float(re.search(r"\\Phi\([\d.]+\) = ([\d.]+)", txt).group(1))
        return 1.0 - phi_val

    if iid == "g_quant_numeric_0041":
        n = float(re.search(r"n = (\d+)", txt).group(1))
        k = float(re.search(r"\$(\d+)\$ heads", txt).group(1))
        z = abs((k / n - 0.5) / math.sqrt(0.25 / n))
        return 2.0 * (1.0 - 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))))

    if iid == "g_quant_numeric_0046":
        n = float(re.search(r"n = (\d+)", txt).group(1))
        sx = float(re.search(r"\\sum x_i = (\d+)", txt).group(1))
        sy = float(re.search(r"\\sum y_i = (\d+)", txt).group(1))
        sxx = float(re.search(r"\\sum x_i\^2 = (\d+)", txt).group(1))
        sxy = float(re.search(r"\\sum x_i y_i = (\d+)", txt).group(1))
        return (n * sxy - sx * sy) / (n * sxx - sx * sx)

    if iid == "g_quant_numeric_0055":
        sst = float(re.search(r"\\mathrm\{SST\} = (\d+)", txt).group(1))
        sse = float(re.search(r"\\mathrm\{SSE\} = (\d+)", txt).group(1))
        return 1.0 - sse / sst

    if iid == "g_quant_numeric_0059":
        p = float(re.search(r"p = (\d+)", txt).group(1))
        n = float(re.search(r"n = (\d+)", txt).group(1))
        sst = float(re.search(r"\\mathrm\{SST\} = (\d+)", txt).group(1))
        sse = float(re.search(r"\\mathrm\{SSE\} = (\d+)", txt).group(1))
        return 1.0 - (sse / (n - p - 1)) / (sst / (n - 1))

    if iid == "g_quant_numeric_0064":
        groups = re.findall(r"n_\d=(\d+), \\bar\{y\}_\d=(\d+)", txt)
        ns = [int(a) for a, _ in groups]
        ms = [float(b) for _, b in groups]
        grand = sum(n * m for n, m in zip(ns, ms)) / sum(ns)
        return sum(n * (m - grand) ** 2 for n, m in zip(ns, ms))

    if iid == "g_quant_numeric_0073":
        phi_ar = float(re.search(r"\\phi = ([\d.]+)", txt).group(1))
        k = int(re.search(r"k = (\d+)", txt).group(1))
        return phi_ar ** k

    if iid == "g_quant_numeric_0082":
        mat_txt = re.search(r"\\begin\{pmatrix\}(.+?)\\end\{pmatrix\}", txt).group(1)
        rows = [[float(v) for v in r.split(" & ")] for r in mat_txt.split(r" \\ ")]
        P = np.array(rows)
        P2 = P @ P
        return float(P2[0, 0])

    if iid == "g_quant_numeric_0091":
        vx = int(re.search(r"\\mathrm\{Var\}\(X\) = (\d+)", txt).group(1))
        vy = int(re.search(r"\\mathrm\{Var\}\(Y\) = (\d+)", txt).group(1))
        cov = int(re.search(r"\\mathrm\{Cov\}\(X, Y\) = (-?\d+)", txt).group(1))
        m = re.search(r"\\mathrm\{Var\}\((\d+)X \+ (\d+)Y\)", txt)
        a, b = int(m.group(1)), int(m.group(2))
        return a * a * vx + b * b * vy + 2 * a * b * cov

    if iid == "g_quant_numeric_0100":
        mx = float(re.search(r"\\mu_X = (-?\d+)", txt).group(1))
        my = float(re.search(r"\\mu_Y = (-?\d+)", txt).group(1))
        sx = float(re.search(r"\\sigma_X = ([\d.]+)", txt).group(1))
        sy = float(re.search(r"\\sigma_Y = ([\d.]+)", txt).group(1))
        rho = float(re.search(r"\\rho = (-?[\d.]+)", txt).group(1))
        x0 = float(re.search(r"\\mid X = (-?\d+)", txt).group(1))
        return my + rho * (sy / sx) * (x0 - mx)

    if iid == "g_quant_numeric_0109":
        mat_txt = re.search(r"\\begin\{pmatrix\}(.+?)\\end\{pmatrix\}", txt).group(1)
        rows = [[float(v) for v in r.split(" & ")] for r in mat_txt.split(r" \\ ")]
        return float(max(np.linalg.eigvalsh(np.array(rows))))

    if iid == "g_quant_numeric_0118":
        mat_txt = re.search(r"\\begin\{pmatrix\}(.+?)\\end\{pmatrix\}", txt).group(1)
        rows = [[float(v) for v in r.split(" & ")] for r in mat_txt.split(r" \\ ")]
        return float(np.linalg.svd(np.array(rows), compute_uv=False)[0])

    if iid == "g_quant_numeric_0127":
        m = re.search(r"(\d+)x \+ (\d+)y = (\d+)", txt)
        a, b, c = float(m.group(1)), float(m.group(2)), float(m.group(3))
        return (c * c) / (a * a + b * b)

    if iid == "g_quant_numeric_0136":
        v = float(re.search(r"V = (\d+)", txt).group(1))
        s = float(re.search(r"spread of \$([\d.]+)\$", txt).group(1))
        return v - s / 2.0

    if iid == "g_quant_numeric_0145":
        v = float(re.search(r"V = (\d+)", txt).group(1))
        s = float(re.search(r"s = ([\d.]+)", txt).group(1))
        q = float(re.search(r"q = \+?(-?\d+)", txt).group(1))
        gamma = float(re.search(r"r = V - ([\d.]+)q", txt).group(1))
        return (v - gamma * q) + s / 2.0

    if iid == "g_quant_numeric_0152":
        s = float(re.search(r"s = ([\d.]+)", txt).group(1))
        gamma = float(re.search(r"V - ([\d.]+)q", txt).group(1))
        return s / (2.0 * gamma)

    if iid == "g_quant_numeric_0134":
        c = float(re.search(r"x \+ y \+ z = (\d+)", txt).group(1))
        return (6.0 * c * c) / 11.0

    raise KeyError(f"No independent solver defined for {iid}")


def test_all_items_pass_check_item_and_spread():
    items = g.generate(0)
    assert len(items) == len(g.SKILLS) * 9 == 153
    assert [err for it in items for err in check_item(it)] == []
    assert check_spread(items) == []
    assert len({it["id"] for it in items}) == len(items)
    assert len({it["question_text"] for it in items}) == len(items)

    # Every skill has at least 5 items and at least one easy, medium, hard
    skill_bands = {s: {"easy": 0, "medium": 0, "hard": 0} for s in g.SKILLS}
    for it in items:
        assert re.fullmatch(r"g_quant_numeric_\d{4}", it["id"])
        assert it["family"] == "quant_numeric"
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
    published = Path("bank/out/quant_numeric.jsonl").read_bytes()
    assert _lines(items_a) == published


def test_independent_re_solve_20_items():
    items_by_id = {it["id"]: it for it in g.generate(0)}
    target_ids = [
        "g_quant_numeric_0001", "g_quant_numeric_0010", "g_quant_numeric_0011",
        "g_quant_numeric_0019", "g_quant_numeric_0023", "g_quant_numeric_0028",
        "g_quant_numeric_0032", "g_quant_numeric_0037", "g_quant_numeric_0041",
        "g_quant_numeric_0046", "g_quant_numeric_0055", "g_quant_numeric_0059",
        "g_quant_numeric_0064", "g_quant_numeric_0073", "g_quant_numeric_0082",
        "g_quant_numeric_0091", "g_quant_numeric_0100", "g_quant_numeric_0109",
        "g_quant_numeric_0118", "g_quant_numeric_0127", "g_quant_numeric_0134",
        "g_quant_numeric_0136", "g_quant_numeric_0145", "g_quant_numeric_0152",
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
    assert len(mcqs) >= 60
    keys = Counter(it["answer"] for it in mcqs)
    for k in "ABCD":
        assert 0.15 <= keys[k] / len(mcqs) <= 0.35
    for it in mcqs:
        assert len(set(it["options"])) == 4
        assert len({float(o) for o in it["options"]}) == 4
        key_idx = "ABCD".index(it["answer"])
        assert [bool(r) for r in it["distractor_reasons"]] == [i != key_idx for i in range(4)]
        assert all("near-miss" not in r.lower() for r in it["distractor_reasons"])


def test_difficulty_distribution_and_bands():
    items = g.generate(0)
    counts = Counter(it["difficulty_raw"] for it in items)
    assert all(c <= len(items) * 0.4 for c in counts.values())
    assert all(len({r for r in counts if band(r) == b}) >= 3 for b in ("easy", "medium", "hard"))


def test_multiple_seeds():
    for seed in range(5):
        items = g.generate(seed)
        assert [err for it in items for err in check_item(it)] == []
        assert check_spread(items) == []
        assert len({it["question_text"] for it in items}) == len(items)
