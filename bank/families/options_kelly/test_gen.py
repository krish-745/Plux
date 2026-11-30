import re
import math
from collections import Counter
from pathlib import Path
import json
from fractions import Fraction as F

import numpy as np

from bank.common import check_item, check_spread
from bank.families.options_kelly.gen import generate, position_cases, risk_cases


def test_items():
    items = generate(0)
    assert items == generate(0)
    assert not check_spread(items)
    for item in items:
        assert not check_item(item)
        t = item["question_text"]
        selected = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
        value = None if item.get("risk_shape", {}).get("metric") == "side" else F(selected)
        nums = [int(x) for x in re.findall(r"\d+", t)]
        if "risk_shape" in item:
            shape = item["risk_shape"]
            if shape["metric"] == "side":
                assert selected == "Buy call and discounted strike; sell stock and put"
                assert 7 + 110/1.1 < 105 + 4
                for spot in (0, 105, 110, 200):
                    assert max(spot-110, 0) + 110 == spot + max(110-spot, 0)
            elif shape["metric"] == "interest":
                expected = {"discounted_strike": 110/1.1, "interest_call": 105+4-110/1.1,
                            "interest_arbitrage": 105+4-7-110/1.1}[shape["name"]]
                assert abs(float(value)-expected) < 1e-9
            else:
                _, shares, legs = next(case for case in risk_cases() if case[0] == shape["name"])
                def independent(s):
                    return shares*(s-100) + sum(sign*((max(s-k, 0) if kind == "call" else max(k-s, 0))-premium) for sign, kind, k, premium in legs)
                if shape["metric"] == "maximum profit":
                    assert value == max(independent(s) for s in range(201))
                elif shape["metric"] == "maximum loss":
                    assert value == -min(independent(s) for s in range(201))
                else:
                    assert independent(value) == 0
                    assert not any(independent(F(i, 2)) == 0 for i in range(int(value*2)))
        elif "net returns -1" in t:
            grid = np.linspace(0, 0.999, 100001)
            growth = .3*np.log1p(-grid) + .4*np.log1p(grid) + .3*np.log1p(2*grid)
            assert abs(float(value) - grid[int(np.argmax(growth))]) < .00002
        elif "exceed half Kelly" in t:
            assert abs(float(value) - (math.log(1.2**.6*.8**.4)-math.log(1.1**.6*.9**.4))) < .0000005
        elif "half the full Kelly" in t:
            assert abs(float(value) - math.log(1.1**.6 * .9**.4)) < .0000005
        elif "twice the full Kelly" in t:
            assert abs(float(value) - math.log(1.4**.6 * .6**.4)) < .0000005
        elif t.startswith("For a "):
            name = t.split(":")[0][6:]
            _, shares, legs = next(case for case in position_cases() if case[0] == name)
            independent = shares * 8
            for sign, kind, strike, premium in legs:
                intrinsic = max(108-strike, 0) if kind == "call" else max(strike-108, 0)
                independent += sign * (intrinsic-premium)
            assert value == independent
        elif "natural-log growth" in t:
            assert abs(float(value) - math.log(15/16)/2) < 0.0000005
        elif "A long call" in t or "A short call" in t or "A long put" in t or "A short put" in t:
            k, premium, s = nums
            payoff = max(s-k, 0) if "call" in t else max(k-s, 0)
            assert value == (payoff-premium) * (-1 if "short" in t else 1)
        elif "straddle" in t:
            k, premium, s = nums
            assert value == max(s-k, 0) + max(k-s, 0) - 2*premium
        elif "spread" in t:
            k, premium, high, credit, s = nums
            assert value == max(s-k, 0) - max(s-high, 0) - premium + credit
        elif "parity" in t:
            stock, put, pv = nums[:3]
            if "half the strike" in t:
                pv /= 2
            if "risk-free" in t:
                assert value == nums[3] - (stock + put - pv)
            else:
                assert value == stock + put - pv
        else:
            frac = re.search(r"probability (\d+)(?:/(\d+))?", t)
            x = F(int(frac.group(1)), int(frac.group(2) or 1))
            if "Two independent" in t:
                p, odds = 1-(1-x)**2, F(5, 2)
            elif "loses" in t:
                p, odds = 1-x, F(3, 2)
            else:
                p, odds = x, F(1)
            grid = np.linspace(0, 0.999, 10001)
            growth = float(p)*np.log1p(float(odds)*grid) + float(1-p)*np.log1p(-grid)
            assert abs(float(value)-grid[int(np.argmax(growth))]) < 0.0002


def test_written_bytes_and_key_distribution():
    items = generate(0)
    counts = Counter(x["answer"] for x in items if x["format"] == "mcq")
    assert all(.15 <= counts[k] / sum(counts.values()) <= .35 for k in "ABCD")
    expected = (Path(__file__).parents[2] / "out" / "options_kelly.jsonl").read_bytes()
    assert encoded(items) == expected
    assert encoded(generate(0)) == expected


def test_distinct_structural_shapes():
    items = generate(0)
    risk = {(x["risk_shape"]["name"], x["risk_shape"]["metric"]) for x in items if "risk_shape" in x}
    assert len(risk) == 28  # eight positions times three questions, plus four parity questions
    assert len(position_cases()) == 8
    texts = [x["question_text"] for x in items]
    core = ["long call", "short call", "long put", "short put", "straddle profit", "spread profit",
            "Two independent trials", "net returns -1"]
    assert all(any(marker in text for text in texts) for marker in core)
    assert len(risk) + len(position_cases()) + len(core) >= 40


def test_difficulty_distribution():
    items = generate(0)
    counts = Counter(item["difficulty_raw"] for item in items)
    assert max(counts.values()) <= .4 * len(items)
    assert all(len(set(counts) & set(range(lo, hi + 1))) >= 3 for lo, hi in ((4, 7), (8, 11), (12, 16)))


def encoded(items):
    return "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(items, key=lambda x: x["id"])).encode("utf-8")
