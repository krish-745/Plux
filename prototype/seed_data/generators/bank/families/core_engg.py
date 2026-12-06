"""Build the T285 bank families from the reviewed seed-zero question set."""

import json
from functools import cache
from pathlib import Path

from bank.common import PARTS, leaf_skills, write_items
from bank.families.core_engg_hints import HINTS, ITEM_HINTS
from seed.core_engg.items.core_items import generate as generate_staged_items

COURSES = ("mex14", "mex18", "mex20", "mex24", "mex33")
REVIEW = Path(__file__).resolve().parents[2] / "seed/core_engg/review/a3.jsonl"
DIFFICULTY = {
    "easy": (1, 1, 2, 2),
    "medium": (2, 2, 3, 3),
    "hard": (3, 3, 4, 4),
}


def disagreed_ids():
    rows = map(json.loads, REVIEW.read_text(encoding="utf-8").splitlines())
    return {row["ref"] for row in rows if row["kind"] == "item" and row["verdict"] == "disagree"}


def to_bank_item(staged):
    parts = dict(zip(PARTS, DIFFICULTY[staged["level"]]))
    item = {field: staged[field] for field in (
        "id", "family", "format", "question_text", "answer", "solution", "checked_by",
    )}
    item["tests"] = [test.copy() for test in staged["tests"]]
    item["difficulty_parts"] = parts
    item["difficulty_raw"] = sum(parts.values())
    skill = item["tests"][0]["skill"]
    nudge, step = ITEM_HINTS.get(item["id"], HINTS[skill])
    item["hint"] = {"nudge": nudge, "step": step}

    if item["format"] == "mcq":
        item["options"] = staged["options"].copy()
        item["distractor_reasons"] = staged["distractor_reasons"].copy()
        item["distractor_reasons"]["ABCD".index(item["answer"])] = ""
    else:
        item["answer_value"] = float(item["answer"])
        item["tolerance"] = staged["tolerance"]

    if item["id"] == "g_core_mex14_0022":
        # The source counts one phase despite describing both solid and liquid.
        components, phases = 1, 2
        degrees = components - phases + 1
        # At fixed pressure the pure metal has temperature as its sole free variable.
        # Equality of solid and liquid chemical potentials imposes one constraint.
        variables = {"temperature"}
        constraints = {"equal chemical potentials"}
        independent_degrees = len(variables) - len(constraints)
        if degrees != independent_degrees:
            raise ValueError("Pure-metal melting phase counts disagree")
        item.update(
            answer=str(degrees), answer_value=float(degrees),
            solution="Solid and liquid coexist, so P = 2 and C = 1. At fixed pressure, F = C − P + 1 = 0.",
            checked_by="fixed-pressure phase rule vs temperature fixed by equality of chemical potentials",
        )
    elif item["id"] == "g_core_mex24_0011":
        item["question_text"] = item["question_text"].replace("20 + 4l.", "20 + 4l (l in mm).")
    elif item["id"] == "g_core_mex33_0020":
        item["solution"] = (
            "The secondary-face contacts prevent translation normal to that face and rotation about the "
            "primary-face normal, removing two degrees of freedom."
        )
    elif item["id"] == "g_core_mex33_0021":
        item["solution"] = (
            "The primary and secondary faces have already fixed the rotations. The tertiary locator prevents "
            "the remaining translation, removing one degree of freedom."
        )
    return item


@cache
def _staged_items():
    return generate_staged_items()


def generate(course):
    rejected = disagreed_ids()
    skills = leaf_skills("me")
    return [to_bank_item(row) for row in _staged_items()[course]
            if row["id"] not in rejected and all(test["skill"] in skills for test in row["tests"])]


def main(course):
    items = generate(course)
    path = write_items(f"core_{course}", items)
    print(f"{len(items)} items -> {path}")


if __name__ == "__main__":
    for course in COURSES:
        main(course)
