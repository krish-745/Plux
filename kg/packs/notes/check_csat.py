#!/usr/bin/env python3
"""Check arithmetic and answer text for the original CSAT notes."""
from fractions import Fraction
from itertools import permutations
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require_text(filename: str, *answers: str) -> None:
    text = (ROOT / filename).read_text(encoding="utf-8")
    for answer in answers:
        assert answer in text, f"{filename}: missing answer literal {answer!r}"


# Reverse percentages, including the check against the stated reduction.
price_before_discount = Fraction(84, 1) / Fraction(4, 5)
assert price_before_discount == 105
discount_amount = price_before_discount * Fraction(1, 5)
assert discount_amount == 21
assert price_before_discount - discount_amount == 84
ratio_one_part = Fraction(105, 2 + 3)
assert ratio_one_part == 21
ratio_share_two = ratio_one_part * 2
ratio_share_three = ratio_one_part * 3
assert (ratio_share_two, ratio_share_three) == (42, 63)
practice_price = Fraction(68, 1) / Fraction(85, 100)
assert practice_price == 80
practice_discount = practice_price * Fraction(15, 100)
assert practice_discount == 12
assert practice_price - practice_discount == 68
require_text("csat_percentages_ratios.md", "105", "80", "$42", "$63")

# Weighted table means, preserving exact fractions until display.
worked_weighted_mean = Fraction(5 * 72 + 3 * 84, 5 + 3)
assert worked_weighted_mean == Fraction(153, 2)
practice_weighted_mean = Fraction(5 * 60 + 3 * 90, 5 + 3)
assert practice_weighted_mean == Fraction(285, 4)
require_text("csat_tables.md", "76.5", "71.25")

# Constant work and travel rates.
pages_per_minute = Fraction(420, 7)
assert pages_per_minute == 60
pages_in_15_minutes = pages_per_minute * 15
assert pages_in_15_minutes == 900
travel_hours = Fraction(168, 56)
assert travel_hours == 3
require_text("csat_rates.md", "60 pages per minute", "900 pages", "3 hours")

# Enumerate all distinct ordered placements and role assignments.
book_arrangements = list(permutations(range(5), 3))
role_assignments = list(permutations(range(6), 2))
assert len(book_arrangements) == 60
assert len(role_assignments) == 30
require_text("csat_counting.md", "60 arrangements", "30 assignments")

print("CSAT note numeric checks passed.")
