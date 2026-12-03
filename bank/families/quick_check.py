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
DECIMAL_TOLERANCE = 0.5 * 10 ** -DECIMAL_PLACES


def numeric_key(value):
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    with localcontext() as context:
        context.prec = len(str(abs(value.numerator))) + len(str(value.denominator)) + DECIMAL_PLACES
        return format(Decimal(value.numerator) / Decimal(value.denominator), f".{DECIMAL_PLACES}f")


def option_pool(case):
    wrongs = {value: reason for value, reason in case.distractors
              if value != case.result and case.domain is not None and value in case.domain}
    below = [(str(value), reason) for value, reason in wrongs.items() if value < case.result]
    above = [(str(value), reason) for value, reason in wrongs.items() if value > case.result]
    return below, above


def balanced_ranks(pools, rng, require_mcq):
    # A rank is possible when there are enough real misconceptions on both sides.
    choices = [[i for i, (below, above) in enumerate(pools) if len(below) >= rank and len(above) >= 3 - rank]
               for rank in range(4)]
    for indexes in choices:
        rng.shuffle(indexes)

    def place(rank, assigned, seen):
        for index in choices[rank]:
            if index in seen or assigned.get(index) == rank:
                continue
            seen.add(index)
            if index not in assigned or place(assigned[index], assigned, seen):
                assigned[index] = rank
                return True
        return False

    # Assign in groups containing each rank once. An augmenting path can move an
    # earlier item to another rank when a later rank has fewer eligible items.
    assigned = {}
    for _ in range(min(map(len, choices))):
        trial = assigned.copy()
        if not all(place(rank, trial, set()) for rank in rng.sample(range(4), 4)):
            break
        assigned = trial
    if require_mcq:
        # A bridge family may need a fixed-size set whose size is not a multiple of four.
        for rank in rng.sample(range(4), 4):
            if len(assigned) == len(pools):
                break
            place(rank, assigned, set())
        if len(assigned) != len(pools):
            raise ValueError("required multiple-choice set cannot balance all ranks")
    return assigned


def generate(family, builders, alternates, seed, *, require_mcq=False):
    """Produce one of each skill's templates at every difficulty level."""
    if builders.keys() != alternates.keys():
        raise ValueError(f"{family}: each skill needs exactly two templates")
    items = []
    cases = []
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
            items.append(item)
            cases.append(case)

    rng = Random(f"{seed}:{family}:choices")
    pools = [option_pool(case) for case in cases]
    ranks = balanced_ranks(pools, rng, require_mcq)
    positions = iter([position for _ in range((len(ranks) + 3) // 4) for position in rng.sample(range(4), 4)])
    for index, (item, case) in enumerate(zip(items, cases, strict=True)):
        if index in ranks:
            if case.result not in case.domain:
                raise ValueError(f"{item['id']}: answer is outside its domain")
            below, above = pools[index]
            rank = ranks[index]
            options = rng.sample(below, rank) + rng.sample(above, 3 - rank)
            rng.shuffle(options)
            position = next(positions)
            options.insert(position, (str(case.result), ""))
            item.update(format="mcq", options=[value for value, _ in options],
                        answer="ABCD"[position], distractor_reasons=[reason for _, reason in options])
        else:
            answer = numeric_key(case.result)
            tolerance = 0
            if "." in answer:
                item["question_text"] += DECIMAL_INSTRUCTION
                tolerance = DECIMAL_TOLERANCE
            item.update(format="numeric", answer=answer, answer_value=float(answer), tolerance=tolerance)
    return items
