"""Shared constructors for parameterized domain-accurate practice & holdout items."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Item:
    family: str
    prompt: str
    format: str
    answer: int | float | list[int]
    difficulty: int
    options: list[str] | None = None


def numeric(family: str, prompt: str, answer: int | float | Fraction, difficulty: int) -> Item:
    if isinstance(answer, Fraction):
        answer = int(answer) if answer.denominator == 1 else round(float(answer), 6)
    assert type(answer) in (int, float), (family, answer)
    assert 1 <= difficulty <= 10
    return Item(family, prompt, "numeric", answer, difficulty)


def choice(
    family: str,
    prompt: str,
    correct: object,
    wrong: list[object],
    variant: int,
    difficulty: int,
) -> Item:
    options = [str(correct), *[str(w) for w in wrong]]
    assert len(set(options)) == len(options) == 4, (family, options)
    rotation = (variant + len(family) + difficulty) % len(options)
    options = options[rotation:] + options[:rotation]
    return Item(family, prompt, "mcq", [options.index(str(correct))], difficulty, options)


def select(
    family: str,
    prompt: str,
    statements: list[tuple[str, bool]],
    variant: int,
    difficulty: int,
) -> Item:
    rotation = (variant + len(family) + difficulty) % len(statements)
    ordered = statements[rotation:] + statements[:rotation]
    ans = [i for i, (_, ok) in enumerate(ordered) if ok]
    opts = [text for text, _ in ordered]
    assert 0 < len(ans) < len(opts), (family, ans)
    assert len(set(opts)) == len(opts)
    return Item(family, prompt, "msq", ans, difficulty, opts)
