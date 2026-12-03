"""The graph, read offline from kg/seed/kg.seed.gz, so the case checker and the claim cases need no database."""
from __future__ import annotations

import gzip
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "kg" / "seed" / "kg.seed.gz"          # 3.1 layout
SEED_DIR = ROOT / "seed_data" / "kg"                # 2.5 base layout: seed_data/kg/<graph>/kg_*.json
CARDS = ROOT / "engine" / "data" / "cards.sample.json"  # v2 card ids aren't settled (T042 open); the sample map stands in


@dataclass
class Graph:
    nodes: dict[str, str] = field(default_factory=dict)           # id -> kind
    skills: dict[str, tuple[str, str]] = field(default_factory=dict)  # id -> (graph, name)
    requires: set[tuple[str, str]] = field(default_factory=set)    # (skill, prerequisite)
    cards: set[str] = field(default_factory=set)                   # card ids from the sample card map

    def known(self, i: str) -> bool:
        return i in self.nodes or i in self.cards


def _load_dir(root: Path) -> Graph:
    g = Graph()
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        rd = lambda t: json.loads((d / f"{t}.json").read_text(encoding="utf-8")) if (d / f"{t}.json").exists() else []
        for n in rd("kg_nodes"):
            g.nodes[n["id"]] = n["kind"]
        for s in rd("kg_skills"):
            g.skills[s["id"]] = (d.name, s["name"])
        for e in rd("kg_edges"):
            if e.get("type") == "requires":
                g.requires.add((e["src"], e["dst"]))
    return g


@lru_cache(maxsize=1)
def load(path: str = str(SEED)) -> Graph:
    if not Path(path).exists() and SEED_DIR.exists():
        g = _load_dir(SEED_DIR)
        if CARDS.exists():
            g.cards = {c["id"] for c in json.loads(CARDS.read_text(encoding="utf-8"))["cards"]}
        return g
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
