#!/usr/bin/env python3
"""Verify numeric examples in the original mental arithmetic practice note."""

from fractions import Fraction
from pathlib import Path


NOTE = Path(__file__).with_name("mental_arithmetic.md")


def rounded_hundredths(value: Fraction) -> str:
    """Round a nonnegative fraction to hundredths, with ties away from zero."""
    hundredths = (value.numerator * 100 * 2 + value.denominator) // (
        2 * value.denominator
    )
    return f"{hundredths // 100}.{hundredths % 100:02d}"


def main() -> None:
    text = NOTE.read_text(encoding="utf-8")

    three_eighths = Fraction(240) * Fraction(3, 8)
    forty_percent = Fraction(40, 100) * 250
    rounded = rounded_hundredths(Fraction(11, 18))
    practice_amount = Fraction(256) * Fraction(7, 16)
    practice_share = practice_amount / 320 * 100

    assert three_eighths == 90
    assert forty_percent == 100
    assert rounded == "0.61"
    assert practice_amount == 112
    assert practice_share == 35

    for answer in ("90", "100", "0.61", "112", "35%"):
        assert answer in text, f"Answer {answer!r} missing from {NOTE}"

    print("Verified numeric examples: 90, 100, 0.61, 112, 35%")


if __name__ == "__main__":
    main()
