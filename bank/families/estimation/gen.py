"""Offline estimation questions from a captured WDI snapshot.

Difficulty rule: the first tier gives the order of magnitude; the second gives
only a broad regional comparison; the third gives no numerical anchor. These
receive 4, 8 and 12 respectively, pending calibration on real answers.
"""
import json
from pathlib import Path
from random import Random

from bank.common import write_items


def generate(seed=0):
    figures = json.loads(Path(__file__).with_name("figures.json").read_text(encoding="utf-8"))
    rng = Random(seed)
    rng.shuffle(figures)
    items = []
    for n, figure in enumerate(figures):
        level = n % 3 + 1
        value = figure["value"]
        if level == 1:
            order = 10 ** (len(str(value)) - 1)
            hint = f" It is between {order:,} and {10*order:,}."
        elif level == 2:
            hint = " Use the country's approximate total population as a starting point."
        else:
            hint = " Make an order-of-magnitude estimate without a numerical hint."
        part = {k: level for k in ("concepts", "length", "insight", "calculation")}
        items.append({"id": f"g_estimation_{n+1:04d}", "family": "estimation", "format": "numeric",
                      "question_text": f"Estimate the female population of {figure['country']} in {figure['year']}.{hint}",
                      "answer": str(value), "answer_value": float(value), "log_tolerance": 0.3,
                      "solution": f"The recorded WDI estimate is {value:,}; a factor-of-two estimate is accepted.",
                      "tests": [{"skill": "x_fermi_estimation" if n % 2 else "x_estimation_sanity_checks", "w": 1}],
                      "difficulty_parts": part, "difficulty_raw": sum(part.values()), "checked_by": "offline WDI snapshot",
                      "source": figure})
    return items


if __name__ == "__main__":
    write_items("estimation", generate())
