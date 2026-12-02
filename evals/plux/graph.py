"""The graph, read offline from seed_data/kg/<graph>/*.json (the seed kg/load_pg.py loads), so the case checker and the
claim cases need no database. The old kg/seed/kg.seed.gz is gone from the base."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "seed_data" / "kg"
CARDS = ROOT / "engine" / "data" / "cards.sample.json"  # v2 card ids aren't settled (T042 open); the sample map stands in


@dataclass
class Graph:
    nodes: dict[str, str] = field(default_factory=dict)           # id -> kind
    skills: dict[str, tuple[str, str]] = field(default_factory=dict)  # id -> (graph, name)
    requires: set[tuple[str, str]] = field(default_factory=set)    # (skill, prerequisite)
    cards: set[str] = field(default_factory=set)                   # card ids from the sample card map

    def known(self, i: str) -> bool:
        return i in self.nodes or i in self.cards


def _rows(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


@lru_cache(maxsize=1)
def load(path: str = str(SEED)) -> Graph:
    g = Graph()
    for folder in sorted(p for p in Path(path).iterdir() if p.is_dir()):
        for r in _rows(folder / "kg_nodes.json"):
            g.nodes[r["id"]] = r["kind"]
        for r in _rows(folder / "kg_skills.json"):
            g.skills[r["id"]] = (folder.name, r["name"])
        for r in _rows(folder / "kg_edges.json"):
            if r["type"] == "requires":
                g.requires.add((r["src"], r["dst"]))  # (skill, prerequisite)
    if CARDS.exists():
        g.cards = {c["id"] for c in json.loads(CARDS.read_text(encoding="utf-8"))["cards"]}
    return g
