import json
import math
import re
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from bank.common import band, check_item, check_spread
from bank.families.me_numeric import generate as g


def _lines(rows):
    return "".join(
        json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
        for r in sorted(rows, key=lambda r: r["id"])
    ).encode("utf-8")


def _stored_val(item):
    if item["format"] == "numeric":
        return float(F(item["answer"]))
    return float(F(item["options"]["ABCD".index(item["answer"])]))


def _assert_matches_stored(item, calc_val):
    stored = _stored_val(item)
    if item["format"] == "numeric":
        tol = max(item["tolerance"], 1e-3 * max(1.0, abs(stored)))
        assert math.isclose(calc_val, stored, abs_tol=tol + 1e-6), f"{item['id']}: {calc_val} vs {stored}"
    else:
        assert math.isclose(calc_val, stored, rel_tol=1e-3, abs_tol=0.02), f"{item['id']}: {calc_val} vs {stored}"


def _nums(text):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", text)]


def _independent_solve(item):
    """Parse stem text and solve independently without calling generator templates."""
    iid = item["id"]
    txt = item["question_text"]
    skill = item["tests"][0]["skill"]

    if skill == "flexure_composite_pure_bending" and "solid rectangular" in txt:
        b = float(re.search(r"b = (\d+)", txt).group(1))
        h = float(re.search(r"h = (\d+)", txt).group(1))
        M = float(re.search(r"M = (\d+)", txt).group(1)) * 1e6
        return 6.0 * M / (b * h * h)

    if skill == "flexure_composite_pure_bending" and "symmetric I-section" in txt:
        bf = float(re.search(r"b_f = (\d+)", txt).group(1))
        tf = float(re.search(r"t_f = (\d+)", txt).group(1))
        H = float(re.search(r"H = (\d+)", txt).group(1))
        tw = float(re.search(r"t_w = (\d+)", txt).group(1))
        M = float(re.search(r"M = (\d+)", txt).group(1)) * 1e6
        hw = H - 2 * tf
        I = (bf * H**3 - (bf - tw) * hw**3) / 12.0
        return M * (H / 2.0) / I

    if skill == "conduction_fourier_law_1d" and "flat metal plate" in txt:
        L = float(re.search(r"L = (\d+)", txt).group(1)) / 1000.0
        A = float(re.search(r"A = ([\d.]+)", txt).group(1))
        k = float(re.search(r"k = (\d+)", txt).group(1))
        T1 = float(re.search(r"T_1 = (\d+)", txt).group(1))
        T2 = float(re.search(r"T_2 = (\d+)", txt).group(1))
        return k * A * (T1 - T2) / L

    if skill == "conduction_fourier_law_1d" and "placed in series" in txt:
        A = float(re.search(r"A = (\d+)", txt).group(1))
        Ls = [float(x) / 1000.0 for x in re.findall(r"L_\d = (\d+)", txt)]
        ks = [float(x) for x in re.findall(r"k_\d = (\d+)", txt)]
        T1 = float(re.search(r"T_1 = (\d+)", txt).group(1))
        T2 = float(re.search(r"T_2 = (\d+)", txt).group(1))
        R = sum(L / (k * A) for L, k in zip(Ls, ks))
        return (T1 - T2) / R

    if skill == "rankine_cycle_efficiency" and "In an ideal Rankine cycle" in txt:
        hs = [float(re.search(rf"h_{i} = (\d+)", txt).group(1)) for i in range(1, 5)]
        h1, h2, h3, h4 = hs
        return 100.0 * ((h3 - h4) - (h2 - h1)) / (h3 - h2)

    if skill == "rankine_cycle_efficiency" and "reheat Rankine" in txt:
        hs = [float(re.search(rf"h_{i} = (\d+)", txt).group(1)) for i in range(1, 7)]
        h1, h2, h3, h4, h5, h6 = hs
        return 100.0 * ((h3 - h4) + (h5 - h6) - (h2 - h1)) / ((h3 - h2) + (h5 - h4))

    if skill == "brayton_cycle_efficiency" and "work ratio" in txt:
        T1 = float(re.search(r"T_1 = (\d+)", txt).group(1))
        T3 = float(re.search(r"T_3 = (\d+)", txt).group(1))
        rp = float(re.search(r"r_p = (\d+)", txt).group(1))
        return 1.0 - (T1 / T3) * (rp ** (0.4 / 1.4))

    if skill == "brayton_cycle_efficiency" and "specific heat ratio" in txt:
        rp = float(re.search(r"r_p = (\d+)", txt).group(1))
        return 100.0 * (1.0 - rp ** (-0.4 / 1.4))

    if skill == "bernoulli_streamline_energy" and "tapers from" in txt:
        D1 = float(re.search(r"D_1 = (\d+)", txt).group(1))
        D2 = float(re.search(r"D_2 = (\d+)", txt).group(1))
        V1 = float(re.search(r"V_1 = (\d+)", txt).group(1))
        P1 = float(re.search(r"P_1 = (\d+)", txt).group(1))
        V2 = V1 * (D1 / D2) ** 2
        return P1 - 0.5 * 1000.0 * (V2**2 - V1**2) / 1000.0

    if skill == "bernoulli_streamline_energy" and "static pressure drop" in txt:
        D1 = float(re.search(r"D_1 = (\d+)", txt).group(1)) / 1000.0
        D2 = float(re.search(r"D_2 = (\d+)", txt).group(1)) / 1000.0
        dP = float(re.search(r"P_1 - P_2 = (\d+)", txt).group(1)) * 1000.0
        A2 = math.pi * D2**2 / 4.0
        V2 = math.sqrt(2.0 * dP / (1000.0 * (1.0 - (D2 / D1) ** 4)))
        return A2 * V2 * 1000.0

    if skill == "convection_newton_cooling" and "flat heated plate" in txt:
        m = re.search(r"\$([\d.]+)\\text\{ m\} \\times ([\d.]+)\\text\{ m\}\$", txt)
        L, W = float(m.group(1)), float(m.group(2))
        Ts = float(re.search(r"T_s = (\d+)", txt).group(1))
        Tinf = float(re.search(r"T_\\infty = (\d+)", txt).group(1))
        h = float(re.search(r"h = (\d+)", txt).group(1))
        return h * L * W * (Ts - Tinf)

    if skill == "convection_newton_cooling" and "quenched in a bath" in txt:
        D = float(re.search(r"D = (\d+)", txt).group(1)) / 1000.0
        Ti = float(re.search(r"T_i = (\d+)", txt).group(1))
        Tinf = float(re.search(r"T_\\infty = (\d+)", txt).group(1))
        h = float(re.search(r"h = (\d+)", txt).group(1))
        T = float(re.search(r"T = (\d+)", txt).group(1))
        tau = 7800.0 * 460.0 * (D / 6.0) / h
        return -tau * math.log((T - Tinf) / (Ti - Tinf))

    if skill == "euler_forward_method" and "2 steps" in txt:
        m = re.search(r"dy/dt = (-?\d+)y \+ (\d+)", txt)
        a, b = int(m.group(1)), int(m.group(2))
        y = float(re.search(r"y\(0\) = (\d+)", txt).group(1))
        h = float(re.search(r"h = ([\d.]+)", txt).group(1))
        for _ in range(2):
            y = y + h * (a * y + b)
        return y

    if skill == "newton_viscosity" and "sliding" not in txt and "slides at" in txt:
        A = float(re.search(r"A = ([\d.]+)", txt).group(1))
        U = float(re.search(r"U = (\d+)", txt).group(1))
        h = float(re.search(r"h = (\d+)", txt).group(1)) / 1000.0
        mu = float(re.search(r"\\mu = ([\d.]+)", txt).group(1))
        return mu * A * U / h

    if skill == "particle_newton_second_law" and "pulled up a rough incline" in txt:
        m = float(re.search(r"m = (\d+)", txt).group(1))
        F_pull = float(re.search(r"F = (\d+)", txt).group(1))
        mu = float(re.search(r"\\mu_k = ([\d.]+)", txt).group(1))
        return (F_pull - m * 9.81 * (0.6 + mu * 0.8)) / m

    if skill == "rectilinear_motion_kinematics" and "constant acceleration" in txt:
        v0 = float(re.search(r"v_0 = (\d+)", txt).group(1))
        a = float(re.search(r"a = (\d+)", txt).group(1))
        t = float(re.search(r"t = (\d+)", txt).group(1))
        return v0 * t + 0.5 * a * t**2

    if skill == "sdof_equation_of_motion" and "f_n" in txt:
        m = float(re.search(r"m = (\d+)", txt).group(1))
        k = float(re.search(r"k = (\d+)", txt).group(1))
        return math.sqrt(k / m) / (2.0 * math.pi)

    if skill == "strain_energy_bending" and "transverse point load" in txt:
        L = float(re.search(r"L = (\d+)", txt).group(1))
        EI = float(re.search(r"EI = (\d+)", txt).group(1))
        P = float(re.search(r"P = (\d+)", txt).group(1))
        return (P**2 * L**3 * 1000.0) / (6.0 * EI)

    if skill == "integral_momentum_equation" and "flat plate" in txt:
        D = float(re.search(r"D = (\d+)", txt).group(1)) / 1000.0
        V = float(re.search(r"V = (\d+)", txt).group(1))
        return 1000.0 * (math.pi * D**2 / 4.0) * V**2

    if skill == "hertz_contact_stress" and "identical elastic spheres" in txt:
        R = float(re.search(r"R = (\d+)", txt).group(1))
        E = float(re.search(r"E = (\d+)", txt).group(1)) * 1000.0
        nu = float(re.search(r"\\nu = ([\d.]+)", txt).group(1))
        F_N = float(re.search(r"F = (\d+)", txt).group(1))
        E_star = E / (2.0 * (1.0 - nu**2))
        R_star = R / 2.0
        return (1.0 / math.pi) * (6.0 * F_N * E_star**2 / R_star**2) ** (1.0 / 3.0)

    raise AssertionError(f"No independent parser for {iid}: {txt}")


def test_all_items_pass_check_and_spread():
    items = g.generate(0)
    assert len(items) == len(g.SKILLS) * 9 == 126
    assert [err for it in items for err in check_item(it)] == []
    assert check_spread(items) == []
    assert len({it["id"] for it in items}) == len(items)
    assert len({it["question_text"] for it in items}) == len(items)
    for it in items:
        assert re.fullmatch(r"g_me_numeric_\d{4}", it["id"])
        assert it["family"] == "me_numeric"
        assert 1 <= len(it["tests"]) <= 2
        assert all(t["skill"] in g.SKILLS for t in it["tests"])
        lines = [ln for ln in it["solution"].splitlines() if ln.strip()]
        assert 2 <= len(lines) <= 5, f"{it['id']} solution lines: {len(lines)}"


def test_per_skill_counts_and_bands():
    items = g.generate(0)
    counts = {s: Counter() for s in g.SKILLS}
    for it in items:
        b = band(it["difficulty_raw"])
        for t in it["tests"]:
            counts[t["skill"]][b] += 1
    for s, c in counts.items():
        assert sum(c.values()) >= 5, f"{s} total < 5"
        assert c["easy"] >= 1 and c["medium"] >= 1 and c["hard"] >= 1, f"{s}: {c}"


def test_deterministic_and_published_output_matches():
    items = g.generate(0)
    assert _lines(items) == _lines(g.generate(0))
    published = Path("bank/out/me_numeric.jsonl").read_bytes()
    assert _lines(items) == published


def test_independently_resolve_20_items():
    items = {it["id"]: it for it in g.generate(0)}
    sample_ids = [
        "g_me_numeric_0001", "g_me_numeric_0004",
        "g_me_numeric_0010", "g_me_numeric_0013",
        "g_me_numeric_0019", "g_me_numeric_0025",
        "g_me_numeric_0028", "g_me_numeric_0031",
        "g_me_numeric_0037", "g_me_numeric_0040",
        "g_me_numeric_0046", "g_me_numeric_0049",
        "g_me_numeric_0055",
        "g_me_numeric_0064",
        "g_me_numeric_0073",
        "g_me_numeric_0082",
        "g_me_numeric_0091",
        "g_me_numeric_0100",
        "g_me_numeric_0109",
        "g_me_numeric_0118",
    ]
    assert len(sample_ids) == 20
    for iid in sample_ids:
        it = items[iid]
        calc = _independent_solve(it)
        _assert_matches_stored(it, calc)


def test_mcq_options_distinct_named_reasons_and_key_balance():
    items = g.generate(0)
    mcqs = [it for it in items if it["format"] == "mcq"]
    assert len(mcqs) >= 40
    keys = Counter(it["answer"] for it in mcqs)
    for k in "ABCD":
        assert 0.15 <= keys[k] / len(mcqs) <= 0.35
    for it in mcqs:
        assert len(set(it["options"])) == 4
        assert len({float(F(o)) for o in it["options"]}) == 4
        key_idx = "ABCD".index(it["answer"])
        assert [bool(r) for r in it["distractor_reasons"]] == [i != key_idx for i in range(4)]
        assert all("near-miss" not in r for r in it["distractor_reasons"])


def test_numeric_items_state_rounding_and_units():
    items = g.generate(0)
    nums = [it for it in items if it["format"] == "numeric"]
    assert len(nums) >= 40
    for it in nums:
        txt = it["question_text"]
        assert ("Give an exact integer." in txt) or re.search(r"Round to \d+ decimal places?\.", txt), it["id"]
        assert re.search(r"(MPa|W|kPa|L/s|m/s|m/s\$\^2\$|rad/s|Hz|seconds|s|J|kJ|N|N\$\\cdot\$m|m|percent|dimensionless|\\zeta|\\delta|y\(|\\^\{\\circ\}\\text\{C\}|\^\{\\circ\}C|\\circ\\text\{C\})", txt), it["id"]
