"""The graph, read offline from kg/seed/kg.seed.gz, so the case checker and the claim cases need no database."""
from __future__ import annotations

import gzip
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "kg" / "seed" / "kg.seed.gz"
CARDS = ROOT / "engine" / "data" / "cards.sample.json"  # v2 card ids aren't settled (T042 open); the sample map stands in


@dataclass
class Graph:
    nodes: dict[str, str] = field(default_factory=dict)           # id -> kind
    skills: dict[str, tuple[str, str]] = field(default_factory=dict)  # id -> (graph, name)
    requires: set[tuple[str, str]] = field(default_factory=set)    # (skill, prerequisite)
    cards: set[str] = field(default_factory=set)                   # card ids from the sample card map

    def known(self, i: str) -> bool:
        return i in self.nodes or i in self.cards


@lru_cache(maxsize=1)
def load(path: str = str(SEED)) -> Graph:
    g, graph, table = Graph(), None, None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("\\. graph "):
                graph = line.split()[2]
                continue
            if line.startswith("\\. "):
                table = line.split()[1]
                continue
            row = line.rstrip("\n").split("\t")
            if table == "kg_nodes":
                g.nodes[row[0]] = row[1]
            elif table == "kg_skills":
                g.skills[row[0]] = (graph, row[1])
            elif table == "kg_edges" and row[2] == "requires":
                g.requires.add((row[0], row[1]))
    if CARDS.exists():
        g.cards = {c["id"] for c in json.loads(CARDS.read_text(encoding="utf-8"))["cards"]}
    return g
