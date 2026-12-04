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
import threading
import time

from pydantic import BaseModel, PrivateAttr

from kb import db, retrieve, vectors

log = logging.getLogger("kb.ground")
SKILLS = 10      # skills returned for the top node
PASSAGE_NODES = 8  # ranked nodes used to scope passage search
VEC_NEAR = 10    # a top node with no word match must be this high in the vector list, else low_rank


class Grounding(BaseModel):
    nodes: list[dict]       # find_nodes rows after the frontier fuse: id, level, kind, graph, name, rank
    skills: list[str]       # what the top node stands for; empty on no_node and low_rank
    passages: list[dict]    # retrieve.passages rows, each with its sources and pages
    fallback: str | None    # None, "no_node", "low_rank", "no_scope" (skills resolved, no material; `skills` says which) or "no_vector"
    ms: dict[str, int]      # embed, nodes, passages
    _qv: tuple[str, str] | bool = PrivateAttr(default=False)

    @property
    def query_vector(self) -> tuple[str, str] | bool:
        """The vector used for this search, or False for word-only search."""
        return self._qv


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


def _embed(text: str):
    """The query vector, or False after EMBED_TIMEOUT_MS (2,500 ms by default). A daemon thread waits on the provider
    because a hung call can ignore cancellation. Database checks stay on the caller's thread so an app with one
    connection per thread does not open one per turn."""
    model = vectors.model_key()
    if not model or not (text or "").strip() or model in vectors.building:
        return False
    with db.cursor() as cur:  # the same test as retrieve.question_vector: are there vectors for this model yet
        cur.execute("SELECT EXISTS (SELECT 1 FROM kg_vectors WHERE model = %s) AS x", (model,))
        if not cur.fetchone()["x"]:
            return False
    out = []
    t = threading.Thread(target=lambda: out.append(vectors.query_vector(text)), daemon=True)
    t.start()
    t.join(vectors.query_timeout())
    return (out[0] if out else None) or False


def _store_event(query_sha: str, graphs: list[str], reason: str, ms: dict, turn_id: int | None) -> None:
    with db.cursor() as cur, cur.connection.transaction():  # a savepoint: a failed insert leaves the caller's transaction usable
        cur.execute("INSERT INTO retrieval_events (turn_id, query_sha, graphs, reason, ms) VALUES (%s, %s, %s, %s, %s)",
                    (turn_id, query_sha, graphs, reason, json.dumps(ms)))


def ground(graphs: str | list[str], text: str, frontier: list[str] | None = None, k: int = 5,
           turn_id: int | None = None, qv: tuple[str, str] | None | bool = None, *,
           record_event: bool = True, widen: bool = False) -> Grounding:
    """Nodes, skills and cited passages for the student's words. `graphs`: the graphs the student may see.
    `frontier`: their frontier skill ids, best first; a node both searched for and on the frontier rises.
    `turn_id`: stored with a fallback event so the trace can join it to the turn.
    `qv`: reuse a (model, halfvec) pair, use False for words only, or let ground embed when None.
    `widen`: when the resolved skills have no material, False (default) returns no passages and `fallback="no_scope"`;
    True searches the whole visible graph instead, rows marked `in_scope` False, `fallback` still "no_scope"."""
    graphs = [graphs] if isinstance(graphs, str) else list(graphs)
    marks = [time.perf_counter()]
    if qv is None:
        qv = _embed(text)
    marks.append(time.perf_counter())
    found = retrieve.find_nodes(graphs, text, retrieve.POOL, qv=qv, lists=True)
    words, vec, nodes = found["words"], found["vec"], found["hits"]
    near = neighbourhood(graphs, frontier or [])
    if near and (words or vec):
        nodes = retrieve.node_rows(retrieve.rrf([words, vec, near])[:retrieve.POOL])
    if nodes:
        from kb import node_contract
        with db.cursor() as cur:
            nodes = node_contract.enrich_rows(cur.connection, nodes)
    reason = None
    if not nodes:
        reason = "no_node"
    elif nodes[0]["id"] not in words and nodes[0]["id"] not in vec[:VEC_NEAR]:
        reason = "low_rank"
    top = None if reason else retrieve.resolve_hits(graphs, nodes, SKILLS)
    skills = top["skills"] if top else []
    marks.append(time.perf_counter())
    passage_skills = retrieve._skills_of(graphs, nodes[:PASSAGE_NODES]) if top else []
    if passage_skills and not retrieve.scope_of(graphs, passage_skills):
        reason = "no_scope"
    passages = [] if reason == "no_scope" and not widen else retrieve.passages(
        graphs, text, skills=passage_skills, k=k, qv=qv)
    marks.append(time.perf_counter())
    if not reason and not qv:
        reason = "no_vector"
    ms = {name: round(1000 * (b - a)) for name, a, b in zip(("embed", "nodes", "passages"), marks, marks[1:])}
    if reason and record_event:
        sha = hashlib.sha256((text or "").encode("utf-8")).hexdigest()
        log.info("retrieval_fallback %s", json.dumps({"query_sha": sha, "graphs": graphs, "reason": reason}))
        try:
            _store_event(sha, graphs, reason, ms, turn_id)
        except Exception:  # noqa: BLE001  a lost trace row never costs the student their answer
            log.warning("retrieval_events write failed", exc_info=True)
    result = Grounding(nodes=nodes, skills=skills, passages=passages, fallback=reason, ms=ms)
    result._qv = qv
    return result
