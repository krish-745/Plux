"""A synthetic item bank: placeholders until streams 3 and 4 merge the real question bank.

12 items per card, difficulty spread evenly over 0.1..0.9, the last two flagged as traps.
Every id starts with `syn:` so nothing here can be mistaken for a real question.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from evals.sim.model import Item

CARDS = yaml.safe_load((Path(__file__).resolve().parents[1] / "students" / "cards.yaml").read_text(encoding="utf-8"))
PER_CARD = 12


def bank() -> dict[str, list[Item]]:
    out = {}
    for card in CARDS["cards"]:
        items = []
        for i in range(PER_CARD):
            d = round(0.1 + 0.8 * i / (PER_CARD - 1), 3)
            items.append(Item(f"syn:{card}:{i:02d}", card, d, trap=i >= PER_CARD - 2))
        out[card] = items
    return out
