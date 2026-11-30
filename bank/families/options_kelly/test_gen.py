import re
import math
from collections import Counter
from pathlib import Path
import json
from fractions import Fraction as F

import numpy as np

from bank.common import check_item, check_spread
from bank.families.options_kelly.gen import generate, position_cases


def test_items():
    items = generate(0)
    assert items == generate(0)
    assert not check_spread(items)
    for item in items:
        assert not check_item(item)
        t = item["question_text"]
        value = F(item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"])
        nums = [int(x) for x in re.findall(r"\d+", t)]
        if "net returns -1" in t:
            grid = np.linspace(0, 0.999, 100001)
            growth = .3*np.log1p(-grid) + .4*np.log1p(grid) + .3*np.log1p(2*grid)
            assert abs(float(value) - grid[int(np.argmax(growth))]) < .00002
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


def encoded(items):
    return "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(items, key=lambda x: x["id"])).encode("utf-8")
