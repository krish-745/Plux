from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path
import re

from bank.common import band, check_item, check_spread
from bank.families.gre_algebra.gen import QC_OPTIONS, generate


def _selected(it):
    if it["format"] == "mcq":
        return it["options"]["ABCD".index(it["answer"])]
    return it["answer"]


def test_items_and_independent_verification():
    items = generate(0)
    assert items == generate(0)
    assert not check_spread(items)
    assert 50 <= len(items) <= 75

    for it in items:
        assert not check_item(it)
        t = it["question_text"]
        m = it["meta"]
        kind = m["kind"]
        sel = _selected(it)

        if kind == "qc":
            assert it["options"] == QC_OPTIONS
            tag = m["tag"]
            if tag == "qc_lin_gt":
                x = F(17 - 5, 2)
                assert x > 5 and it["answer"] == "A"
            elif tag == "qc_exp_lt":
                assert 2 ** 5 < 2 ** 3 * 2 ** 3 and it["answer"] == "B"
            elif tag == "qc_fn_eq":
                assert 3 * 5 - 4 == 11 and it["answer"] == "C"
            elif tag == "qc_sq_unk":
                assert 5 > 4 and -5 < 4 and it["answer"] == "D"
            elif tag == "qc_quad_gt":
                assert all(x * x - 4 * x + 7 > 2 for x in (0, 1, 2, 3, 4)) and it["answer"] == "A"
            elif tag == "qc_sys_lt":
                x, y = F(3), F(1)
                assert 3 * x - 2 * y == 7 and x + 2 * y == 5 and 2 * y < x and it["answer"] == "B"
            elif tag == "qc_exp_eq":
                assert all((a ** 3) ** 2 * a ** -4 == a ** 2 for a in (2, 3, -5)) and it["answer"] == "C"
            elif tag == "qc_ineq_unk":
                assert (2 * 2 - 0 > 3 and 2 > 0) and (2 * 10 - 15 > 3 and 10 < 15) and it["answer"] == "D"
            elif tag == "qc_unit_root_gt":
                assert all(x ** 0.5 > x ** 2 for x in (0.01, 0.25, 0.5, 0.9)) and it["answer"] == "A"
            elif tag == "qc_comp_lt":
                assert (2 * (3 ** 2) - 1) < ((2 * 3 - 1) ** 2) and it["answer"] == "B"
            elif tag == "qc_slope_eq":
                assert F(10 - 4, 5 - 1) == F(3, 2) and it["answer"] == "C"
            elif tag == "qc_disc_unk":
                assert (7 ** 2 - 36 > 0 and 7 > 6) and ((-7) ** 2 - 36 > 0 and -7 < 6) and it["answer"] == "D"
            elif tag == "qc_rate_gt":
                assert F(3, 2) > F(4, 3) and it["answer"] == "A"
            elif tag == "qc_quad_eq":
                h = lambda x: -x * x + 8 * x - 10
                assert h(4) == h(3) + 1 and it["answer"] == "C"
            continue

        val = F(sel)
        if kind == "lin1":
            assert m["a"] * val + m["b"] == m["rhs"]
        elif kind in ("sys2", "sys_combo"):
            a1, b1, c1 = m["a1"], m["b1"], F(m["c1"])
            a2, b2, c2 = m["a2"], m["b2"], F(m["c2"])
            det = a1 * b2 - a2 * b1
            sx = (c1 * b2 - c2 * b1) / det
            sy = (a1 * c2 - a2 * c1) / det
            assert a1 * sx + b1 * sy == c1 and a2 * sx + b2 * sy == c2
            if kind == "sys_combo":
                assert val == 2 * sx - 3 * sy
            else:
                assert val == (sx + sy if m["ask"] == "sum" else sx)
        elif kind == "ineq":
            a, b, c, mode = m["a"], m["b"], m["c"], m["mode"]
            if mode == "max_int":
                xs = [x for x in range(-50, 50) if a * x + b <= c]
                assert val == max(xs)
            elif mode == "min_int":
                xs = [x for x in range(-50, 50) if a * x + b <= c]
                assert val == min(xs)
            elif mode == "count_pos":
                assert val == sum(1 for x in range(1, 50) if abs(a * x + b) <= c)
            else:
                assert val == sum(1 for x in range(-50, 50) if abs(a * x + b) < c)
        elif kind == "lin_exp":
            nums = [int(x) for x in re.findall(r"-?\d+", t)]
            base, p1, p2, rhs = nums[0], 1 if nums[1] == nums[0] else nums[1], nums[1] if len(nums) == 3 else nums[2], nums[-1]
            # Verify base^(expr) == rhs
            if f"{base}^{{x +" in t:
                assert base ** (val + p2) == rhs
            else:
                assert base ** (p1 * val - abs(p2)) == rhs
        elif kind == "base_4":
            assert 4 ** (val + 1) == 2 ** (3 * val - 1)
        elif kind == "base_9":
            assert 9 ** (val + 2) == 27 ** (val - 1)
        elif kind == "frac_exp":
            assert 8 ** (2 * val - 1) == 4 ** (val + 3)
        elif kind == "rad_sum":
            assert abs(float(val) - (48 ** 0.5 + 108 ** 0.5) / (3 ** 0.5)) < 1e-9
        elif kind == "rad_prod":
            assert abs(float(val) - (50 ** 0.5 + 18 ** 0.5) / (2 ** 0.5)) < 1e-9
        elif kind == "exp_eval":
            assert val == F(2 ** 4, 2)
        elif kind == "exp_sub":
            assert val == F(5 ** 2, 3)
        elif kind == "quad_root":
            a, b, c, mode = m["a"], m["b"], m["c"], m["mode"]
            if mode == "sum_roots":
                assert val == F(-b, a)
            elif mode == "prod_roots":
                assert val == F(c, a)
            else:
                disc = (b * b - 4 * a * c) ** 0.5
                assert abs(float(val) - disc / a) < 1e-9
        elif kind == "quad_vert":
            a, b, c, mode = m["a"], m["b"], m["c"], m["mode"]
            vx = F(-b, 2 * a)
            vy = a * vx * vx + b * vx + c
            assert val == (vx if mode == "vertex_x" else vy)
        elif kind == "fn":
            mode = m["mode"]
            if mode == "fg" and "2x + 3" in t:
                assert val == 2 * (5 - 4) + 3
            elif mode == "gf":
                assert val == 2 * (2 ** 2 - 2 * 2 + 3) + 1
            elif mode == "fg" and "2x^2 - x" in t:
                assert val == 2 * ((-2 + 3) ** 2) - (-2 + 3)
            elif mode == "inv":
                assert 3 * val - 5 == 10
            elif mode == "fg" and "\\frac{2x + 1}{x}" in t:
                g3 = 3 * 3 - 1
                assert val == F(2 * g3 + 1, g3)
            elif mode == "solve":
                assert 2 * (3 * val - 2) + 1 == 19
        elif kind == "fn_eval":
            assert val in (F(4 * 3 + 7), F(4 ** 2 - 3 * 4 + 5))
        elif kind == "word":
            mode = m["mode"]
            if mode == "meet":
                assert (45 + 55) * val == 250
            elif mode == "avg":
                assert val == F(240, F(120, 60) + F(120, 40))
            elif mode == "work":
                assert val / 12 + val / 8 == 1
            elif mode == "work_left":
                assert 3 * F(1, 10) + (3 + val) * F(1, 15) == 1
            elif mode == "mix":
                assert F(20, 100) * val + F(50, 100) * 10 == F(30, 100) * (val + 10)
            elif mode == "mix2":
                assert F(15, 100) * 12 + F(40, 100) * val == F(25, 100) * (12 + val)
        elif kind == "rate_e":
            assert val == 18 * F(5, 3)
        elif kind == "drain_work":
            assert val * (F(1, 6) + F(1, 12) - F(1, 8)) == 1
        elif kind == "sys_sq":
            assert 3 * 1 + 4 * 2 == 11 and 5 * 1 - 2 * 2 == 1 and val == 1 ** 2 + 2 ** 2
        elif kind == "coord":
            x1, y1, x2, y2, mode = m["x1"], m["y1"], m["x2"], m["y2"], m["mode"]
            slope = F(y2 - y1, x2 - x1)
            y_int = y1 - slope * x1
            if mode == "slope":
                assert val == slope
            elif mode == "y_int":
                assert val == y_int
            elif mode == "perp_slope":
                assert val * slope == -1
            else:
                assert slope * val + y_int == 0
        elif kind == "coord_perp_int":
            assert F(2, 3) * 6 + val == 1
        else:
            raise AssertionError(f"Unhandled kind {kind}")


def test_written_bytes_and_key_distribution():
    items = generate(0)
    keys = Counter(it["answer"] for it in items if it["format"] == "mcq")
    assert all(0.15 <= keys[k] / sum(keys.values()) <= 0.35 for k in "ABCD")
    expected = (Path(__file__).parents[2] / "out" / "gre_algebra.jsonl").read_bytes()
    encoded = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(items, key=lambda x: x["id"])).encode("utf-8")
    assert encoded == expected


def test_difficulty_distribution():
    items = generate(0)
    counts = Counter(it["difficulty_raw"] for it in items)
    assert max(counts.values()) <= 0.4 * len(items)
    assert all(len(set(counts) & set(range(lo, hi + 1))) >= 3 for lo, hi in ((4, 7), (8, 11), (12, 16)))
    bands = Counter(band(it["difficulty_raw"]) for it in items)
    assert all(bands[b] >= 18 for b in ("easy", "medium", "hard"))
