"""explain_path, forward (LLM v2 step 8 core; PRD v2 04c §3, tool 12; 03e DSY-03). Code builds the path, Plux words it.

Decided 2026-12-01:
- the path is goal -> skill (`needs`, weighted) -> topic -> course (`part_of`), one branch at each step: the heaviest
  topic, then a course from this semester's plan if one teaches the topic, else the first course by code;
- the graph has no edge review status yet, so every edge is "unreviewed" and `hedge` is always true (04c §6's hedged
  wording) until the graph lane adds one;
- `back` stays gated until G-EDGE passes (04c §3).
The skill's proof word comes from views.model rows through context.proof_word, never from the engine's own state.
No tools.py edit here: Claude-A wires this in as tool 12 (wave 3)."""

from __future__ import annotations

from dataclasses import dataclass, field

from prototype.api import db
from prototype.api.context import proof_word

STATUS = "unreviewed"


@dataclass
class Graph:
    needs: dict[tuple[str, str], float | None] = field(default_factory=dict)  # (goal, skill) -> w
    part_of: dict[str, list[tuple[str, float | None]]] = field(default_factory=dict)  # child -> [(parent, w)]
    names: dict[str, str] = field(default_factory=dict)
    kinds: dict[str, str] = field(default_factory=dict)


_GRAPH: Graph | None = None


def _w(x) -> float | None:
    return float(x) if x is not None else None


def graph(conn=None) -> Graph:
    """The goal, skill, topic and course slice of the graph, read from Postgres once. `conn`: read through that
    connection instead, uncached (tests point it at the dev graph without binding the app's connection)."""
    global _GRAPH
    if conn is not None or _GRAPH is None:
        g = Graph()
        with (conn.cursor() if conn is not None else db.cursor()) as cur:
            cur.execute("SELECT id, kind FROM kg_nodes")
            g.kinds = {r["id"]: r["kind"] for r in cur.fetchall()}
            for table, col in (("kg_goals", "name"), ("kg_skills", "name"), ("kg_topics", "name"),
                               ("kg_courses", "name")):
                cur.execute(f"SELECT id, {col} AS name FROM {table}")
                g.names.update({r["id"]: r["name"] for r in cur.fetchall() if r["name"]})
            cur.execute("SELECT src, dst, w FROM kg_edges WHERE type = 'needs'")
            g.needs = {(r["src"], r["dst"]): _w(r["w"]) for r in cur.fetchall()}
            cur.execute("SELECT e.src, e.dst, e.w FROM kg_edges e JOIN kg_nodes n ON n.id = e.src "
                        "WHERE e.type = 'part_of' AND n.kind IN ('skill', 'topic') ORDER BY e.src, e.dst")
            for r in cur.fetchall():
                g.part_of.setdefault(r["src"], []).append((r["dst"], _w(r["w"])))
        if conn is not None:
            return g
        _GRAPH = g
    return _GRAPH


def _step(g: Graph, node: str, edge: dict | None, rows: dict | None = None) -> dict:
    kind = g.kinds.get(node) or "node"
    return {"id": node, "kind": kind, "name": g.names.get(node) or node,
            "proof_word": proof_word((rows or {}).get(node)) if kind == "skill" else None, "edge": edge}


def _edge(kind: str, w: float | None) -> dict:
    return {"type": kind, "weight": w, "status": STATUS}


def forward(goal: str | None, skill: str, *, graph: Graph, rows: dict[str, dict],
            semester_courses: list[str]) -> dict:
    """{path: [{id, kind, name, proof_word, edge}], hedge} for "why is this here?". `edge` is the edge into that
    step. A skill the goal doesn't need starts the path itself; an unknown skill is not_found."""
    g = graph
    if g.kinds.get(skill) != "skill":
        return {"error": "not_found", "detail": {"card": skill}}
    path = []
    if goal and (goal, skill) in g.needs:
        path.append(_step(g, goal, None))
        path.append(_step(g, skill, _edge("needs", g.needs[(goal, skill)]), rows))
    else:
        path.append(_step(g, skill, None, rows))
    topics = [(t, w) for t, w in g.part_of.get(skill, []) if g.kinds.get(t) == "topic"]
    if topics:
        topic, tw = sorted(topics, key=lambda x: (-(x[1] or 0.0), x[0]))[0]
        path.append(_step(g, topic, _edge("part_of", tw)))
        courses = sorted((c, w) for c, w in g.part_of.get(topic, []) if g.kinds.get(c) == "course")
        if courses:
            this_sem = [x for x in courses if x[0] in set(semester_courses)]
            course, cw = (this_sem or courses)[0]
            path.append(_step(g, course, _edge("part_of", cw)))
    return {"path": path, "hedge": any(p["edge"] and p["edge"]["status"] != "reviewed" for p in path)}


def explain_path(card: str, direction: str, *, goal: str | None = None, rows: dict[str, dict] | None = None,
                 semester_courses: list[str] | None = None) -> dict:
    """Tool 12's core. `card` is a skill id (our prototype has no cards). `back` waits for G-EDGE."""
    if direction == "back":
        return {"error": "gated", "detail": {"gate": "G-EDGE"}}
    if direction != "forward":
        return {"error": "unsupported", "detail": {"direction": direction}}
    return forward(goal, card, graph=graph(), rows=rows or {}, semester_courses=semester_courses or [])
