"""Package original fixed scenarios for the remaining priority skills."""

from random import Random

from bank.common import write_items
from bank.families.priority_remaining.ai_cases import CASES as AI, COMPUTED_CASES
from bank.families.priority_remaining.software_cases import CASES as SOFTWARE
from bank.families.priority_remaining.systems_cases import CASES as SYSTEMS

FAMILY = "priority_remaining"
DIFFICULTY = ((2, 2, 1, 1), (2, 2, 2, 1), (2, 3, 2, 2),
              (3, 3, 2, 2), (3, 3, 3, 3), (4, 3, 3, 3))
DIMENSIONS = ("concepts", "length", "insight", "calculation")


def generate(seed=0):
    rng = Random(seed)
    groups = AI | SOFTWARE | SYSTEMS
    if len(groups) != len(AI) + len(SOFTWARE) + len(SYSTEMS):
        raise ValueError("Priority case groups overlap")
    items = []
    for skill, rows in sorted(groups.items()):
        for index, ((prompt, correct, distractors, explanation, nudge, step), difficulty) in enumerate(
            zip(rows, DIFFICULTY, strict=True), start=1
        ):
            options = [correct, *distractors]
            rng.shuffle(options)
            parts = dict(zip(DIMENSIONS, difficulty, strict=True))
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
                "format": "mcq", "question_text": prompt, "options": options,
                "answer": "ABCD"[options.index(correct)], "solution": explanation,
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": parts, "difficulty_raw": sum(difficulty),
                "checked_by": ("execution and independently worked value"
                               if index in COMPUTED_CASES.get(skill, ()) else "anchor"),
                "distractor_reasons": ["" if option == correct else explanation for option in options],
                "hint": {"nudge": nudge, "step": step},
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
