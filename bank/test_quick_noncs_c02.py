from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
import math

from bank.families.quick_noncs_c02.gen import FAMILY, METHOD, OUT, generate
from bank.common import check_item
from kg.gates.g1_shape import check as g1


def test_numeric_items_have_independent_answers_coverage_and_g1():
    items = generate()
    expected_skills = {"belt_friction", "jacobians", "wedge_screw_friction", "isometric_scale_views"}
    assert len(items) == 12
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts) == expected_skills
    assert all(count >= 3 for count in counts.values())

    for item in items:
        skill = item["tests"][0]["skill"]
        number = int(item["id"][-2:])
        if skill == "jacobians":
            function, (x, y) = (
                (lambda x, y: (3*x*x + 2*y, x*y + y*y), (2, 1)),
                (lambda x, y: (x*y + x*x, 4*y - x), (1, 3)),
                (lambda x, y: (2*x + y*y, x*x*y), (2, 2)),
            )[number - 1]
            # The central difference is exact for these quadratics in each coordinate.
            dx = [high - low for high, low in zip(function(x+1, y), function(x-1, y), strict=True)]
            dy = [high - low for high, low in zip(function(x, y+1), function(x, y-1), strict=True)]
            expected = (dx[0] * dy[1] - dx[1] * dy[0]) // 4
        elif skill == "belt_friction":
            params = ((0.2, 1.0), (0.25, 2.0), (0.3, 1.5))[number - 1]
            expected = Decimal(str(math.exp(params[0] * params[1]))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        elif skill == "wedge_screw_friction":
            weight, rise, run, mu_num, mu_den = ((300, 3, 4, 1, 4), (500, 5, 12, 1, 3), (800, 8, 15, 1, 5))[number - 1]
            alpha = math.atan2(rise, run)
            phi = math.atan(mu_num / mu_den)
            expected = Decimal(str(weight * math.tan(alpha + phi))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            length = (40, 75, 125)[number - 1]
            hundredths = sum(82 for _ in range(length))
            expected = Decimal(hundredths).scaleb(-2)

        actual = Decimal(item["answer"])
        assert actual == Decimal(str(expected))
        assert item["tolerance"] == (0 if skill == "jacobians" else 0.005)
        ulp = Decimal(1) if skill == "jacobians" else Decimal("0.01")
        for neighbor in (actual - ulp, actual + ulp):
            assert abs(neighbor - actual) > Decimal(str(item["tolerance"]))
        assert item["key_receipt"] == {"method": METHOD, "value": item["answer"]}
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {item['answer']}.")
        assert not check_item(item)
        assert not g1({**item, "kind": "question", "source": "generated"}, item)


def test_generated_file_matches_and_has_unique_rows():
    rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
    assert len(rows) == len({row["id"] for row in rows})
