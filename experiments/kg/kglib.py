"""Load, validate and save stream 4's knowledge graph (kg/cs/<program>/out/graph.json).

The rules come from kg/SCHEMA.md on wbs/4.2-me-graph. Only rules that can be
checked on graph.json alone are here; the semester and elective rules need the
course source files and stay with kg/build.py.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "base"
GRAPHS = BASE / "cs"  # kg/cs on wbs/4.2-me-graph: cse, aids and the shared common/ courses
OUT = HERE / "out"
PROGRAMS = ("cse", "aids")
EDGE_TYPES = {"part_of", "requires", "tests", "covers", "needs", "derived_from"}
ITEM_TYPES = {"question", "note", "goal"}


def base_source() -> dict:
    """Which stream 4 commit base/ was pulled from."""
    path = BASE / "SOURCE.json"
    if not path.exists():
        raise FileNotFoundError("experiments/kg/base/ is empty: run experiments/kg/pull.sh")
    return json.loads(path.read_text())


def load(program: str, root: Path = GRAPHS) -> dict:
    path = root / program / "out" / "graph.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing: run experiments/kg/pull.sh")
    return json.loads(path.read_text())


def save(graph: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # sorted keys and fixed indent so the same graph gives the same bytes
    path.write_text(json.dumps(graph, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


def is_skill(node: dict) -> bool:
    """Skill-tree nodes (courses' topics and leaves) carry no 'type'."""
    return node.get("type") not in ITEM_TYPES


def leaves(graph: dict) -> list[str]:
    return sorted(n["id"] for n in graph["nodes"] if is_skill(n) and n.get("is_leaf"))


def _cycle(nodes: set[str], adj: dict[str, list[str]]) -> list[str]:
    """Nodes left after peeling off everything with no incoming edge (Kahn)."""
    indeg = {n: 0 for n in nodes}
    for a in nodes:
        for b in adj.get(a, ()):
            if b in indeg:
                indeg[b] += 1
    stack = [n for n, d in indeg.items() if d == 0]
    while stack:
        n = stack.pop()
        for b in adj.get(n, ()):
            if b in indeg:
                indeg[b] -= 1
                if indeg[b] == 0:
                    stack.append(b)
    return sorted(n for n, d in indeg.items() if d > 0)


def validate(graph: dict) -> list[str]:
    """Every problem found, as one line each. An empty list means valid."""
    errors: list[str] = []
    for key in ("program", "courses", "nodes", "edges"):
        if key not in graph:
            errors.append(f"missing top-level key '{key}'")
    if errors:
        return errors

    nodes: dict[str, dict] = {}
    for n in graph["nodes"]:
        if n["id"] in nodes:
            errors.append(f"duplicate node id {n['id']}")
        nodes[n["id"]] = n
    course_ids = {c["course_id"] for c in graph["courses"]}
    for n in nodes.values():
        if n.get("type") == "goal":
            continue  # a goal belongs to no course
        if n.get("course_id") not in course_ids:
            errors.append(f"{n['id']}: unknown course {n.get('course_id')}")

    children: dict[str, list[str]] = defaultdict(list)
    requires: dict[str, list[str]] = defaultdict(list)
    weights: dict[tuple[str, str], float] = defaultdict(float)
    seen_edges: set[tuple] = set()

    for e in graph["edges"]:
        t, a, b = e.get("type"), e.get("from"), e.get("to")
        key = (a, t, b)
        if key in seen_edges:
            errors.append(f"duplicate edge {a} -{t}-> {b}")
        seen_edges.add(key)
        if t not in EDGE_TYPES:
            errors.append(f"unknown edge type {t} ({a} -> {b})")
            continue
        if t == "part_of" and b in course_ids and a in nodes:
            # a course's top-level topics hang off the course id itself
            if not is_skill(nodes[a]):
                errors.append(f"part_of {a} -> course {b}: only skill-tree nodes belong to a course")
            continue
        if a not in nodes or b not in nodes:
            errors.append(f"{t} edge {a} -> {b}: unknown endpoint")
            continue
        src, dst = nodes[a], nodes[b]
        if t == "part_of":
            if not (is_skill(src) and is_skill(dst)):
                errors.append(f"part_of {a} -> {b}: both ends must be skill-tree nodes")
            children[b].append(a)
        elif t == "needs":
            if src.get("type") != "goal" or not (is_skill(dst) and dst.get("is_leaf")):
                errors.append(f"needs {a} -> {b}: must run from a goal to a leaf skill")
        elif t == "derived_from":
            if not (src.get("type") == "question" and dst.get("type") == "note"):
                errors.append(f"derived_from {a} -> {b}: must run from a question to a note")
        elif t == "requires":
            if not (is_skill(src) and src.get("is_leaf")):
                errors.append(f"requires {a} -> {b}: only leaf skills may require")
            if not is_skill(dst):
                errors.append(f"requires {a} -> {b}: target must be a skill or topic")
            if a == b:
                errors.append(f"requires {a} -> itself")
            requires[a].append(b)
        else:
            kind = "question" if t == "tests" else "note"
            if src.get("type") != kind:
                errors.append(f"{t} {a} -> {b}: source must be a {kind}")
            if not (is_skill(dst) and dst.get("is_leaf")):
                errors.append(f"{t} {a} -> {b}: target must be a leaf skill")
            w = e.get("w")
            if not isinstance(w, (int, float)) or not 0 < w <= 1:
                errors.append(f"{t} {a} -> {b}: weight {w} not in (0, 1]")
            else:
                weights[(t, a)] += w

    skill_ids = {i for i, n in nodes.items() if is_skill(n)}
    for i in skill_ids:
        has_children = bool(children.get(i))
        if nodes[i].get("is_leaf") == has_children:
            errors.append(f"{i}: is_leaf={nodes[i].get('is_leaf')} but has {len(children.get(i, []))} children")

    for (t, a), total in sorted(weights.items()):
        if t == "tests" and abs(total - 1) > 1e-6:
            errors.append(f"question {a}: tests weights sum to {total:.4f}, not 1")
        if t == "covers" and total > 1 + 1e-6:
            errors.append(f"note {a}: covers weights sum to {total:.4f}, over 1")

    # part_of runs child -> parent; a cycle there or in requires breaks roll-up and planning
    up = defaultdict(list)
    for parent, kids in children.items():
        for k in kids:
            up[k].append(parent)
    if stuck := _cycle(skill_ids, up):
        errors.append(f"part_of cycle among: {', '.join(stuck[:10])}")
    if stuck := _cycle(skill_ids, requires):
        errors.append(f"requires cycle among: {', '.join(stuck[:10])}")
    return errors


def summary(graph: dict) -> dict:
    by_type: dict[str, int] = defaultdict(int)
    for e in graph["edges"]:
        by_type[e["type"]] += 1
    return {
        "nodes": len(graph["nodes"]),
        "leaf_skills": len(leaves(graph)),
        "questions": sum(n.get("type") == "question" for n in graph["nodes"]),
        "notes": sum(n.get("type") == "note" for n in graph["nodes"]),
        "edges": dict(sorted(by_type.items())),
    }
