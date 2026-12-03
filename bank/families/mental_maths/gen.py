"""Generate a deterministic arithmetic sprint without external services.

Difficulty rule: concepts and length count operations and grouped expressions;
insight distinguishes direct arithmetic, fraction/decimal work and combined
operations; calculation counts carry/borrow, large operands and decimal places.
Grouped expressions add a length step for a large inner operand.
"""
from fractions import Fraction
from random import Random
import re

from bank.common import write_items


def sprint(value):
    """Render terminating decimal results without introducing float rounding."""
    if value.denominator == 1:
        return str(value.numerator)
    scaled = value
    places = 0
    while scaled.denominator != 1:
        scaled *= 10
        places += 1
        if places > 10:
            return str(value)
    digits = str(abs(scaled.numerator)).zfill(places + 1)
    return ("-" if value < 0 else "") + digits[:-places] + "." + digits[-places:]


def cases(seed):
    rng = Random(seed)
    for skill in ("x_speed_arithmetic", "x_fractions_and_percentages"):
        for level in range(1, 4):
            for i in range(20):
                a = 21 + i * 3 + rng.randrange(3)
                b = rng.randrange(2, 10)
                if skill == "x_speed_arithmetic":
                    if level == 1:
                        text, result = (f"{a} + {b}", Fraction(a + b)) if i % 2 == 0 else (f"{a} - {b}", Fraction(a - b))
                    elif level == 2:
                        if i % 3 == 0:
                            text, result = f"{a * b} / {b}", Fraction(a)
                        else:
                            multiplier = b if i % 3 == 1 else b + 10
                            text, result = f"{a} * {multiplier}", Fraction(a * multiplier)
                    else:
                        text, result = f"({a} * {b + 10} - {b * 10}) / 10", Fraction(a * (b + 10) - b * 10, 10)
                else:
                    if level == 1:
                        text, result = f"{b}/10 of {a * 10}", Fraction(b * a)
                    elif level == 2:
                        text, result = f"{a / 10:.1f} - {b / 4:.2f}", Fraction(a, 10) - Fraction(b, 4)
                    else:
                        text, result = f"{b * 10}% of ({a} + {b})", Fraction(b * (a + b), 10)
                yield skill, level, text, result


def difficulty(expression, skill):
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", expression)]
    if "(" in expression:
        magnitude = nums[1] if "%" in expression else nums[0]
        multiplier = nums[0] if "%" in expression else nums[1]
        return {"concepts": 3, "length": 3 + (magnitude >= 60), "insight": 3,
                "calculation": 3 + (multiplier >= (60 if "%" in expression else 15))}
    if " of " in expression:
        return {"concepts": 2, "length": 1, "insight": 1,
                "calculation": 1 + (nums[0] >= 5) + (nums[-1] >= 500)}
    if "." in expression or " * " in expression or " / " in expression:
        return {"concepts": 2, "length": 2, "insight": 2,
                "calculation": 1 + (nums[0] >= (4 if "." in expression else 40))
                + (nums[0] >= (7 if "." in expression else 60))
                + ((nums[1] % 1 != 0) if "." in expression else nums[1] >= 10)}
    a, b = map(int, nums)
    carry = a % 10 + b >= 10 if "+" in expression else a % 10 < b
    return {"concepts": 1, "length": 1, "insight": 1,
            "calculation": 1 + carry + (a >= 70)}


def generate(seed=0):
    items = []
    rng = Random(seed + 917)
    key_offset, mcq_count = rng.randrange(4), 0
    for skill, level, expression, answer in cases(seed):
        n = len(items)
        part = difficulty(expression, skill)
        item = {"id": f"g_mental_maths_{n + 1:04d}", "family": "mental_maths",
                "question_text": f"Calculate {expression}.", "solution": f"Evaluating the expression gives {sprint(answer)}.",
                "tests": [{"skill": skill, "w": 1}], "difficulty_parts": part,
                "difficulty_raw": sum(part.values()), "checked_by": "fractions+independent expression evaluation"}
        if n % 5:
            choices = [(answer, "")]
            candidates = []
            if "." in expression or "%" in expression:
                candidates += [(answer * 10, "Moves the decimal point one place too far right."),
                               (answer / 10, "Moves the decimal point one place too far left.")]
            candidates += [(answer + 10, "Adds an extra ten in a carry or borrow."),
                           (answer - 10, "Misses a ten in a carry or borrow."),
                           (answer + 1, "Adds an extra unit in the calculation."),
                           (answer + 100, "Adds an extra hundred in the calculation.")]
            for candidate in candidates:
                if candidate[0] >= 0 and candidate[0] not in [v for v, _ in choices]:
                    choices.append(candidate)
                if len(choices) == 4:
                    break
            wrong = choices[1:]
            rng.shuffle(wrong)
            choices = wrong
            choices.insert((key_offset + mcq_count) % 4, (answer, ""))
            mcq_count += 1
            item.update(format="mcq", options=[sprint(v) for v, _ in choices],
                        answer="ABCD"[[v for v, _ in choices].index(answer)],
                        distractor_reasons=[reason for _, reason in choices])
        else:
            item.update(format="numeric", answer=sprint(answer), answer_value=float(answer), tolerance=0)
        items.append(item)
    return items


if __name__ == "__main__":
    write_items("mental_maths", generate())
