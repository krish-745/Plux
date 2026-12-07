"""The graph as Plux's tools and claim validator read it: seed_data/kg/<graph>/*.json, loaded once, no database.
Notes are not searched here: search_notes uses the decided retrieval, retrieval_port.passages (T228)."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SEED = ROOT / "seed_data" / "kg"
CARDS = ROOT / "engine" / "data" / "cards.sample.json"
WORD = re.compile(r"[a-z0-9]+")


@dataclass
class Graph:
    nodes: dict[str, str] = field(default_factory=dict)                 # id -> kind
    names: dict[str, str] = field(default_factory=dict)                 # skill id -> name
    lexicon: dict[str, set[str]] = field(default_factory=dict)          # lower name or alias -> skill ids
    requires: set[tuple[str, str]] = field(default_factory=set)         # (skill, prerequisite)
    cards: set[str] = field(default_factory=set)


def norm(s: str) -> str:
    return " ".join(WORD.findall(s.lower()))


@lru_cache(maxsize=1)
def graph() -> Graph:
    g = Graph()
    for d in sorted(p for p in SEED.iterdir() if p.is_dir()) if SEED.exists() else []:
        rd = lambda t: json.loads((d / f"{t}.json").read_text(encoding="utf-8")) if (d / f"{t}.json").exists() else []
        for n in rd("kg_nodes"):
            g.nodes[n["id"]] = n["kind"]
        for s in rd("kg_skills"):
            g.names[s["id"]] = s["name"]
            for k in [s["name"], *(s.get("aliases") or [])]:
                g.lexicon.setdefault(norm(k), set()).add(s["id"])
        for e in rd("kg_edges"):
            if e.get("type") == "requires":
                g.requires.add((e["src"], e["dst"]))
    if CARDS.exists():
        g.cards = {c["id"] for c in json.loads(CARDS.read_text(encoding="utf-8"))["cards"]}
    return g


def known(i: str) -> bool:
    g = graph()
    return i in g.nodes or i in g.cards or i in g.names


def prereqs(i: str) -> list[str]:
    return sorted(b for a, b in graph().requires if a == i)[:5]


def dependents(i: str) -> list[str]:
    return sorted(a for a, b in graph().requires if b == i)[:5]


def around(i: str, steps: int) -> list[str]:
    seen, edge = {i}, {i}
    for _ in range(steps):
        edge = {x for n in edge for x in prereqs(n) + dependents(n)} - seen
        seen |= edge
    return sorted(seen)[:6]

