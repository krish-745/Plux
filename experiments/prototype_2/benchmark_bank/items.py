"""Small constructors used by the authored question families."""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Item:
    family: str
    prompt: str
    format: str
    answer: int | float | list[int]
    options: list[str] | None = None


def numeric(family, prompt, answer):
    if isinstance(answer, Fraction):
        answer = round(float(answer), 10)
    assert type(answer) in (int, float), (family, answer)
    return Item(family, prompt, "numeric", answer)


def choice(family, prompt, correct, wrong, variant):
    options = [str(correct), *map(str, wrong)]
    assert len(set(options)) == len(options) == 4, (family, options)
    rotation = (variant + len(family)) % len(options)
    options = options[rotation:] + options[:rotation]
    return Item(family, prompt, "mcq", [options.index(str(correct))], options)


def select(family, prompt, statements, variant):
    rotation = (variant + len(family)) % len(statements)
    ordered = statements[rotation:] + statements[:rotation]
    return Item(family, prompt, "msq", [i for i, (_, ok) in enumerate(ordered) if ok],
                [text for text, _ in ordered])
