"""Offline subset of the base kg/load_pg.py JSON loader, limited to graph metadata.

The donor's compressed seed is absent on 6.4. The SQL loader also opens question
and answer tables. This projection reads only the tables needed for T197.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from evals.plux.spec import sha256

SEED_DIR = Path(__file__).resolve().parents[2] / "seed_data" / "kg"
SEED_ORDER = ("common", "cs", "me", "econ", "founder", "design")
STOP = frozenset({"graph", "tree", "set"})
LEXICON = re.compile(r"\w+", re.UNICODE)


def words(text: str) -> tuple[str, ...]:
    return tuple(LEXICON.findall(text.casefold()))


@dataclass(frozen=True)
class Edge:
    src: str
    dst: str
    type: str
    weight: float | None
    review_state: str | None = None

    def gold(self) -> dict:
        return {"src": self.src, "dst": self.dst, "type": self.type, "weight": self.weight,
                "review_state": self.review_state}


@dataclass
class Graph:
    nodes: dict[str, dict]
    names: dict[str, tuple[str, ...]]
    edges: dict[tuple[str, str, str], Edge]
    requires: set[tuple[str, str]]
    search_terms: dict[tuple[str, ...], set[str]]
    equivalents: set[str]
    digest: str

    def eligible_names(self) -> dict[str, str]:
        """Unambiguous searchable skill names, with short/common names excluded."""
        names = {}
        for node_id, terms in self.names.items():
            if self.nodes[node_id]["kind"] != "skill" or node_id in self.equivalents:
                continue
            for name in terms:
                key = words(name)
                if 4 <= len(name) <= 48 and key and name.casefold() not in STOP and "," not in name:
                    if self.search_terms[key] == {node_id}:
                        names[node_id] = name
                        break
        return names


@lru_cache(maxsize=2)
def load(root: Path = SEED_DIR) -> Graph:
    tables: dict[str, list[dict]] = defaultdict(list)
    fingerprints = []
    for graph in SEED_ORDER:
        for table in ("kg_nodes", "kg_courses", "kg_topics", "kg_skills", "kg_edges"):
            file = root / graph / f"{table}.json"
            data = file.read_bytes()
            fingerprints.append(f"{graph}/{table}:{sha256(data)}")
            tables[table].extend(json.loads(data))
    nodes = {row["id"]: row for row in tables["kg_nodes"]}
    edges = {(row["src"], row["dst"], row["type"]): Edge(
        row["src"], row["dst"], row["type"], row["w"], row.get("review_state", row.get("status")))
             for row in tables["kg_edges"]}
    l1 = {node_id for node_id, row in nodes.items() if row["kind"] in {"course", "area"}}
    l2 = {src for src, dst, kind in edges if kind == "part_of" and dst in l1 and nodes[src]["kind"] == "topic"}
    names = {}
    search_terms = defaultdict(set)
    for table in ("kg_courses", "kg_topics", "kg_skills"):
        for row in tables[table]:
            node_id = row["id"]
            if table == "kg_topics" and node_id not in l1 and node_id not in l2:
                continue
            terms = (row["name"], *tuple(row.get("aliases") or ()))
            names[node_id] = terms
            for term in (*terms, row.get("course_code")):
                if term:
                    search_terms[words(term)].add(node_id)
    requires = {(src, dst) for src, dst, kind in edges if kind == "requires"}
    equivalents = {node for src, dst, kind in edges if kind == "same_as" for node in (src, dst)}
    fingerprint = sha256("\n".join(fingerprints).encode())
    return Graph(nodes, names, edges, requires, dict(search_terms), equivalents, fingerprint)


def partition_requires(graph: Graph) -> dict[str, list[str]]:
    by_skill = defaultdict(list)
    for src, dst in sorted(graph.requires):
        by_skill[src].append(dst)
    return by_skill


def graph_receipt(graph: Graph) -> dict:
    return {"seed_sha256": graph.digest, "nodes": len(graph.nodes),
            "edges": dict(sorted(Counter(edge.type for edge in graph.edges.values()).items()))}
