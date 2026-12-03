"""The graph as Plux's tools and claim validator read it: seed_data/kg/<graph>/*.json, loaded once, no database.
Stream 4 owns retrieval (prototype/api/ground/, from W1); search_notes moves onto ground() when that lands."""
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
STOP = {"what", "is", "a", "an", "the", "of", "how", "does", "do", "can", "you", "explain", "mean", "me", "to", "and",
        "in", "on", "for", "work", "who", "why", "are", "it", "this", "that", "with"}


@dataclass
class Graph:
    nodes: dict[str, str] = field(default_factory=dict)                 # id -> kind
    names: dict[str, str] = field(default_factory=dict)                 # skill id -> name
    lexicon: dict[str, set[str]] = field(default_factory=dict)          # lower name or alias -> skill ids
    requires: set[tuple[str, str]] = field(default_factory=set)         # (skill, prerequisite)
    notes: list[dict] = field(default_factory=list)                     # {id, name, text, words}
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
        for n in rd("kg_notes"):
            text = n.get("note_text") or ""
            g.notes.append({"id": n["id"], "name": n.get("name", ""), "text": text,
                            "words": set(WORD.findall(f"{n.get('name', '')} {text}".lower()))})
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


def search_notes(query: str, card: str | None = None, k: int = 3) -> list[dict]:
    """Word-overlap search over the notes (title words count double). Up to k notes, text cut to 600 chars."""
    q = set(WORD.findall(query.lower())) - STOP
    if not q:
        return []
    scored = []
    for n in graph().notes:
        title = set(WORD.findall(n["name"].lower()))
        s = len(q & n["words"]) + len(q & title)
        if s >= max(1, len(q) * 0.6):
            scored.append((s, n["id"], n))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [{"id": n["id"], "title": n["name"], "text": n["text"][:600]} for _, _, n in scored[:k]]
