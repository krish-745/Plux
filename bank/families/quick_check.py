"""Build objective exercises from a worked result and an independent reference computation."""

from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from random import Random
from typing import Container

from bank.common import PARTS


@dataclass(frozen=True)
class Case:
    prompt: str
    work: str
    result: int | Fraction
    checked: int | Fraction
    method: str
    nudge: str
    step: str
    distractors: tuple[tuple[int | Fraction, str], ...] = ()
    domain: Container[int | Fraction] | None = None


DECIMAL_PLACES = 4
DECIMAL_INSTRUCTION = f" Enter the answer as a decimal rounded to {DECIMAL_PLACES} places."


def numeric_key(value):
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    with localcontext() as context:
        context.prec = len(str(abs(value.numerator))) + len(str(value.denominator)) + DECIMAL_PLACES
        return format(Decimal(value.numerator) / Decimal(value.denominator), f".{DECIMAL_PLACES}f")


def generate(family, builders, alternates, seed):
    """Produce one of each skill's templates at every difficulty level."""
    if builders.keys() != alternates.keys():
        raise ValueError(f"{family}: each skill needs exactly two templates")
    items = []
    for skill, primary in sorted(builders.items()):
        rng = Random(f"{seed}:{skill}")
        prompts = set()
        for variant in range(6):
            level = variant // 2
            builder = (primary, alternates[skill])[variant % 2]
            for _ in range(32):
                case = builder(rng, level)
                if case.result != case.checked:
                    raise ValueError(f"{skill}: {case.method} disagrees for {case.prompt}")
                if case.prompt not in prompts:
                    break
            else:
                raise ValueError(f"{skill}: could not draw a distinct prompt")
            prompts.add(case.prompt)
            parts = dict(zip(PARTS, ((2, 2, 1, 1), (2, 3, 2, 2), (3, 3, 3, 3))[level], strict=True))
            item = {
                "id": f"g_{family}_{skill}_{variant + 1:02d}", "family": family,
                "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
                "checked_by": case.method, "key_receipt": {"method": case.method, "value": str(case.checked)},
                "solution": f"{case.work} The result is {case.result}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
            }
            wrongs = {
                str(value): reason for value, reason in case.distractors
                if value != case.result and case.domain is not None and value in case.domain
            }
            if len(wrongs) >= 3:
                if case.result not in case.domain:
                    raise ValueError(f"{skill}: answer is outside its domain")
                options = [(str(case.result), ""), *list(wrongs.items())[:3]]
                rng.shuffle(options)
                item.update(format="mcq", options=[value for value, _ in options],
                            answer="ABCD"[options.index((str(case.result), ""))],
                            distractor_reasons=[reason for _, reason in options])
            else:
                answer = numeric_key(case.result)
                if "." in answer:
                    item["question_text"] += DECIMAL_INSTRUCTION
                item.update(format="numeric", answer=answer, answer_value=float(answer), tolerance=0)
            items.append(item)
    return items
