"""ground(): the one retrieval call a turn uses (docs/prd_v2/04d section 2; R-235, R-260).

The student's words resolve to graph nodes first, material comes through edges, and hybrid search only ranks inside
that set. Searching the whole graph is the exception, and every time it happens it is logged, as a hash of the question,
never the text. The caller (stream 6) passes the student's visible graphs and frontier skills; nothing about the
student is read here.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time

from pydantic import BaseModel

from kb import db, retrieve

log = logging.getLogger("kb.ground")
SKILLS = 10      # skills handed to passages and the caller
VEC_NEAR = 10    # a top node with no word match must be this high in the vector list, else low_rank


class Grounding(BaseModel):
    nodes: list[dict]       # find_nodes rows after the frontier fuse: id, level, kind, graph, name, rank
    skills: list[str]       # what the top node stands for; empty on no_node and low_rank
    passages: list[dict]    # retrieve.passages rows, each with its sources and pages
    fallback: str | None    # None, "no_node", "low_rank" or "no_vector"
    ms: dict[str, int]      # embed, nodes, passages


def neighbourhood(graphs: list[str], frontier: list[str]) -> list[str]:
    """The frontier fuse's third ranked list: the frontier skills in the given order, then their direct `requires`
    neighbours both ways, then their topic siblings. Only skills of the visible graphs, each once."""
    if not frontier:
        return []
    seen = sorted({v for g in graphs for v in retrieve.visible(g)})
    with db.cursor() as cur:
        cur.execute(
            """WITH f AS (SELECT id, ord FROM unnest(%(f)s::text[]) WITH ORDINALITY AS u(id, ord)),
               hit(id, tier, ord) AS (
                 SELECT id, 0, ord FROM f
                 UNION ALL SELECT e.dst, 1, f.ord FROM f JOIN kg_edges e ON e.src = f.id AND e.type = 'requires'
                 UNION ALL SELECT e.src, 1, f.ord FROM f JOIN kg_edges e ON e.dst = f.id AND e.type = 'requires'
                 UNION ALL SELECT s.src, 2, f.ord FROM f JOIN kg_edges p ON p.src = f.id AND p.type = 'part_of'
                           JOIN kg_edges s ON s.dst = p.dst AND s.type = 'part_of')
               SELECT h.id FROM hit h JOIN kg_nodes n ON n.id = h.id AND n.kind = 'skill' AND n.graph = ANY(%(g)s)
               GROUP BY h.id ORDER BY min(ARRAY[h.tier, h.ord]), h.id LIMIT %(n)s""",
            {"f": list(frontier), "g": seen, "n": retrieve.POOL})
        return [r["id"] for r in cur.fetchall()]


def ground(graphs: str | list[str], text: str, frontier: list[str] | None = None, k: int = 5) -> Grounding:
    """Nodes, skills and cited passages for the student's words. `graphs`: the graphs the student may see.
    `frontier`: their frontier skill ids, best first; a node both searched for and on the frontier rises."""
    graphs = [graphs] if isinstance(graphs, str) else list(graphs)
    marks = [time.perf_counter()]
    qv = retrieve.question_vector(text or "") or False
    marks.append(time.perf_counter())
    found = retrieve.find_nodes(graphs, text, retrieve.POOL, qv=qv, lists=True)
    words, vec, nodes = found["words"], found["vec"], found["hits"]
    near = neighbourhood(graphs, frontier or [])
    if near and (words or vec):
        nodes = retrieve.node_rows(retrieve.rrf([words, vec, near])[:retrieve.POOL])
    reason = None
    if not nodes:
        reason = "no_node"
    elif nodes[0]["id"] not in words and nodes[0]["id"] not in vec[:VEC_NEAR]:
        reason = "low_rank"
    top = None if reason else retrieve.resolve_hits(graphs, nodes, SKILLS)
    skills = top["skills"] if top else []
    marks.append(time.perf_counter())
    passages = retrieve.passages(graphs, text, skills=skills, k=k, qv=qv)
    marks.append(time.perf_counter())
    if not reason and not qv:
        reason = "no_vector"
    if reason:
        log.info("retrieval_fallback %s", json.dumps(
            {"query_sha": hashlib.sha256((text or "").encode("utf-8")).hexdigest(), "graphs": graphs, "reason": reason}))
    return Grounding(nodes=nodes, skills=skills, passages=passages, fallback=reason,
                     ms={name: round(1000 * (b - a))
                         for name, a, b in zip(("embed", "nodes", "passages"), marks, marks[1:])})
