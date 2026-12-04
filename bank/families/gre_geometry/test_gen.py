from collections import Counter
from fractions import Fraction as F
import json
import math
from pathlib import Path

from bank.common import band, check_item, check_spread
from bank.families.gre_geometry.gen import QC_OPTIONS, generate


def _eval_expr(s):
    s = s.replace("pi", str(math.pi))
    if "sqrt(" in s:
        import re
        s = re.sub(r"sqrt\((\d+)\)", lambda m: str(math.sqrt(int(m.group(1)))), s)
    return float(eval(s, {"__builtins__": {}}, {}))


def test_items_and_independent_verification():
    items = generate(0)
    assert items == generate(0)
    assert not check_spread(items)
    assert 45 <= len(items) <= 65

    for it in items:
        assert not check_item(it)
        m = it["meta"]
        kind = m["kind"]

        if kind == "qc":
            assert it["options"] == QC_OPTIONS
            tag = m["tag"]
            if tag == "qc_tri_ang_gt":
                assert 180 - 50 - 60 > 65 and it["answer"] == "A"
            elif tag == "qc_sq_lt":
                assert 4 * 6 < 6 * 6 and it["answer"] == "B"
            elif tag == "qc_dist_eq":
                assert math.hypot(3, 4) == math.hypot(-4, 3) and it["answer"] == "C"
            elif tag == "qc_rect_unk":
                assert 5 * 5 > 21 and 1 * 9 < 21 and it["answer"] == "D"
            elif tag == "qc_dist_gt":
                assert math.hypot(5 - 1, 5 - 2) > 4 and it["answer"] == "A"
            elif tag == "qc_poly_lt":
                assert 3 * 180 / 5 < 4 * 180 / 6 and it["answer"] == "B"
            elif tag == "qc_cyl_cone_eq":
                assert math.pi * 9 * 4 == (1 / 3) * math.pi * 9 * (3 * 4) and it["answer"] == "C"
            elif tag == "qc_tri_ineq_unk":
                assert (8 - 5 < 4 < 8 + 5 and 4 < 7) and (8 - 5 < 10 < 8 + 5 and 10 > 7) and it["answer"] == "D"
            elif tag == "qc_coord_y_gt":
                assert math.sqrt(25 - 16) > 2 and it["answer"] == "A"
            elif tag == "qc_306090_eq":
                assert 2 * 4 == 8 and it["answer"] == "C"
            elif tag == "qc_inscr_sq_lt":
                assert 16 < math.pi * (2 * math.sqrt(2)) ** 2 and it["answer"] == "B"
            elif tag == "qc_coord_line_unk":
                assert math.hypot(3, 3) < 5 < math.hypot(6, 0) and it["answer"] == "D"
            elif tag == "qc_two_circles_gt":
                assert math.hypot(3, 4) > math.hypot(3, 3) and it["answer"] == "A"
            elif tag == "qc_coord_area_lt":
                assert 0.5 * 6 * 5 < 18 and it["answer"] == "B"
            elif tag == "qc_chords_eq":
                assert 2 * math.sqrt(10 ** 2 - 6 ** 2) == 16 and it["answer"] == "C"
            continue

        sel = it["options"]["ABCD".index(it["answer"])] if it["format"] == "mcq" else it["answer"]
        val = _eval_expr(sel)

        if kind == "tri_ang":
            assert val == 180 - m["a"] - m["b"]
        elif kind == "par_ang":
            x = F(180 - m["const_val"], m["x_coeff"] + 1)
            big = m["x_coeff"] * x + m["const_val"]
            assert F(sel) == (min(x, big) if m["target_mode"] == "acute" else max(x, big))
        elif kind == "poly":
            if m["mode"] == "sum":
                assert F(sel) == (m["val"] - 2) * 180
            elif m["mode"] == "each":
                assert F(sel) == F((m["val"] - 2) * 180, m["val"])
            else:
                assert (int(F(sel)) - 2) * 180 == int(F(sel)) * m["val"]
        elif kind == "pyth":
            a, b, c = m["a"], m["b"], m["c"]
            assert a * a + b * b == c * c
            assert F(sel) == (c if m["ask"] == "hyp" else b)
        elif kind == "45_45_90":
            assert abs(val - m["iv"] * math.sqrt(2)) < 1e-9
        elif kind == "30_60_90":
            assert abs(val - (m["iv"] / 2) * math.sqrt(3)) < 1e-9
        elif kind == "30_60_90_area":
            assert abs(val - (math.sqrt(3) / 4) * (m["iv"] ** 2)) < 1e-9
        elif kind == "sim":
            if m["mode"] == "side":
                assert F(sel) == m["s2"] * F(3, 2)
            elif m["mode"] == "area_ratio":
                assert F(sel) == F(m["s2"], m["s1"]) ** 2
            else:
                assert F(sel) == F(m["s1"] * m["s2"], 2) * 4
        elif kind == "inscr":
            assert F(sel) == (2 * m["val"] if m["mode"] == "central" else F(m["val"], 2))
        elif "arc" in kind:
            exact = (m["deg"] / 360) * 2 * math.pi * m["r"]
            assert abs(val - exact) < (0.005 if it["format"] == "numeric" else 1e-9)
        elif "sector" in kind:
            exact = (m["deg"] / 360) * math.pi * (m["r"] ** 2)
            assert abs(val - exact) < (0.005 if it["format"] == "numeric" else 1e-9)
        elif kind == "tangent":
            assert val ** 2 + m["r"] ** 2 == m["d"] ** 2
        elif kind == "chord":
            assert (m["chord"] / 2) ** 2 + val ** 2 == m["r"] ** 2
        elif kind == "rect_perim":
            assert val == 2 * (7 + 4)
        elif kind == "rect_area":
            assert val == 9 * 5
        elif kind == "trap_area":
            assert val == 0.5 * (6 + 10) * 5
        elif kind == "box_vol":
            assert val == 3 * 4 * 5
        elif kind == "box_sa":
            assert val == 2 * (3 * 4 + 3 * 6 + 4 * 6)
        elif kind == "cyl_vol":
            assert abs(val - math.pi * m["r"] ** 2 * m["h"]) < 1e-9
        elif kind == "cyl_sa":
            assert abs(val - (2 * math.pi * m["r"] * m["h"] + 2 * math.pi * m["r"] ** 2)) < 0.005
        elif kind == "cone_vol":
            assert abs(val - (1 / 3) * math.pi * m["r"] ** 2 * m["h"]) < 1e-9
        elif kind == "sph_sa":
            assert abs(val - 4 * math.pi * m["r"] ** 2) < 0.005
        elif kind == "shaded_sq_circ":
            assert abs(val - (m["side"] ** 2 - math.pi * (m["side"] / 2) ** 2)) < 0.005
        elif kind == "dist_int":
            assert val == math.hypot(m["x2"] - m["x1"], m["y2"] - m["y1"])
        elif kind == "dist_orig":
            assert val == math.hypot(6, 8)
        elif kind == "dist_rad":
            assert abs(val - math.hypot(5 - 1, 3 - 1)) < 1e-9
        elif kind == "diam_rad":
            assert val == math.hypot(5 + 1, 10 - 2) / 2
        elif kind == "mid_dist":
            assert val == math.hypot((1 + 7) / 2 - 0, (2 + 10) / 2 - 3)
        elif kind == "coord_perim":
            assert val == math.hypot(3, 4) + math.hypot(3, 4) + 6
        elif kind == "dist_round":
            assert abs(val - math.hypot(8 - 2, 3 + 1)) < 0.005
        elif kind == "coord_circ":
            assert abs(val - 2 * math.pi * math.hypot(7 - 2, 9 + 3)) < 1e-9
        elif kind == "coord_diag":
            assert val == math.hypot(10 + 2, 4 + 1)
        else:
            raise AssertionError(f"Unhandled kind {kind}")


def test_written_bytes_and_key_distribution():
    items = generate(0)
    keys = Counter(it["answer"] for it in items if it["format"] == "mcq")
    assert all(0.15 <= keys[k] / sum(keys.values()) <= 0.35 for k in "ABCD")
    expected = (Path(__file__).parents[2] / "out" / "gre_geometry.jsonl").read_bytes()
    encoded = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(items, key=lambda x: x["id"])).encode("utf-8")
    assert encoded == expected


def test_difficulty_distribution():
    items = generate(0)
    counts = Counter(it["difficulty_raw"] for it in items)
    assert max(counts.values()) <= 0.4 * len(items)
    assert all(len(set(counts) & set(range(lo, hi + 1))) >= 3 for lo, hi in ((4, 7), (8, 11), (12, 16)))
    bands = Counter(band(it["difficulty_raw"]) for it in items)
    assert all(bands[b] >= 15 for b in ("easy", "medium", "hard"))
