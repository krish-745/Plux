"""Build objective exercises from a worked result and an independent reference computation."""

from dataclasses import dataclass
from fractions import Fraction
from random import Random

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


def generate(family, builders, seed):
    """Produce six variants per skill, two at each of three difficulty levels."""
    items = []
    for skill, builder in sorted(builders.items()):
        rng = Random(f"{seed}:{skill}")
        prompts = set()
        for variant in range(6):
            level = variant // 2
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
            # The live practice grader accepts integers but treats fraction strings as multi-part keys.
            numeric = Fraction(case.result).denominator == 1 and "exact fraction" not in case.prompt.lower()
            if numeric and variant % 2 == 0:
                item.update(format="numeric", answer=str(case.result), answer_value=float(case.result), tolerance=0)
            else:
                wrongs = {str(value): reason for value, reason in case.distractors if value != case.result}
                candidates = (
                    (case.result + 1, "This exceeds the computed result by one."),
                    (case.result - 1, "This is one below the computed result."),
                    (case.result * 2, "This doubles the computed result."),
                    (case.result + 2, "This exceeds the computed result by two."),
                )
                for value, reason in candidates:
                    if value != case.result:
                        wrongs.setdefault(str(value), reason)
                options = [(str(case.result), ""), *list(wrongs.items())[:3]]
                rng.shuffle(options)
                item.update(format="mcq", options=[value for value, _ in options],
                            answer="ABCD"[options.index((str(case.result), ""))],
                            distractor_reasons=[reason for _, reason in options])
            items.append(item)
    return items
