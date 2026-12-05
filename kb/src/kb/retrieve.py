"""The retrieval API over the knowledge graphs (docs/architecture/kg-retrieval-plan.md, stream 4).

Kind A, by structure (step 3): you know the skill, so follow edges in SQL; walks over several steps are recursive SQL.
Kind B, by meaning (step 6): find_nodes (all three levels of the skill tree), resolve and passages, hybrid keyword +
vector search merged by RRF.

`graph` is required on every function, with no default. A `cs` or `me` call sees its own graph plus `common`; `founder`
and `design` see only themselves. Every result carries a `graph` tag (the graph that owns the row) and a Source
(kb/sources.py). Lifted from prototype 1.1's prototype/api/retrieve.py, which wrote it to these signatures.
Reads through kb.db.cursor(): DATABASE_URL, or the connection set by kb.db.use().
"""

from __future__ import annotations

import re

from kb import db, figures, sources

GRAPHS = ("common", "cs", "me", "econ", "founder", "design", "upsc")
VISIBLE = {"common": ("common",), "cs": ("cs", "common"), "me": ("me", "common"), "econ": ("econ", "common"),
           "founder": ("founder",), "design": ("design",), "upsc": ("upsc",)}


def visible(graph: str) -> tuple[str, ...]:
    try:
        return VISIBLE[graph]
    except KeyError:
        raise ValueError(f"unknown graph {graph!r}; one of {', '.join(GRAPHS)}") from None


def merge(per_graph: list[list[dict]], limit: int | None = None) -> list[dict]:
    """Merge result lists from several graphs by `rank` (highest first), one row per id, each keeping its `graph` tag.
    Ties keep the earlier graph first, so the programme's own rows come before the goal's."""
    flat = [(-(r.get("rank") or 0.0), gi, ri, r) for gi, rows in enumerate(per_graph) for ri, r in enumerate(rows)]
    flat.sort(key=lambda t: t[:3])
    seen, out = set(), []
    for _, _, _, r in flat:
        k = r.get("id") or r.get("skill")
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out[:limit] if limit else out


def questions_for(graph: str, skill: str, difficulty: tuple[int, int] = (0, 10), exclude: list[str] | None = None,
                  limit: int = 10, with_sources: bool = True) -> list[dict]:
    """Questions that test the skill or its `same_as` duplicates, by edge weight, then closeness to the wanted difficulty.
    A question flagged needs_figure is never served (R-039): its figure is not attached."""
    lo, hi = difficulty
    mid = (lo + hi) / 2
    with db.cursor() as cur:
        cur.execute(
            """SELECT q.id, q.format, q.question_text AS text, q.difficulty, q.source, nq.graph, max(m.w) AS w
               FROM kg_skill_material m
               JOIN kg_questions q ON q.id = m.item AND q.kind = 'question' AND NOT q.needs_figure
               JOIN kg_nodes nq ON nq.id = q.id AND nq.kind = 'question'
               JOIN kg_nodes ns ON ns.id = m.skill AND ns.kind = 'skill'
               WHERE m.skill = %s AND m.type = 'tests' AND nq.graph = ANY(%s) AND ns.graph = ANY(%s)
                 AND q.id <> ALL(%s) AND (q.difficulty IS NULL OR q.difficulty BETWEEN %s AND %s)
               GROUP BY q.id, q.format, q.question_text, q.difficulty, q.source, nq.graph
               ORDER BY max(m.w) DESC NULLS LAST, abs(coalesce(q.difficulty, %s) - %s), q.id
               LIMIT %s""",
            (skill, list(visible(graph)), list(visible(graph)), list(exclude or []), lo, hi, mid, mid, limit),
        )
        rows = [dict(r) for r in cur.fetchall()]
    srcs = sources.sources_of([r["id"] for r in rows]) if with_sources else {}
    for r in rows:
        w = float(r.pop("w") or 0.0)
        r["rank"] = w - 0.001 * abs((r["difficulty"] if r["difficulty"] is not None else mid) - mid)
        if with_sources:
            r["sources"] = [srcs[r["id"]]]
    return rows


def skill_materials(graph: str, skill: str, notes: int = 3, resources: int = 3, text_chars: int = 0) -> dict:
    """Notes (with pages) and resources (with URL and licence) for a skill, by `covers` weight. `sources` lists each once."""
    with db.cursor() as cur:
        cur.execute(
            """SELECT m.item AS id, max(m.w) AS w, nn.kind, nn.graph
               FROM kg_skill_material m JOIN kg_nodes nn ON nn.id = m.item
               JOIN kg_nodes ns ON ns.id = m.skill AND ns.kind = 'skill'
               LEFT JOIN kg_resources r ON r.id = nn.id
               WHERE m.skill = %s AND m.type = 'covers' AND nn.kind IN ('note', 'resource')
                 AND nn.graph = ANY(%s) AND ns.graph = ANY(%s) AND r.licence IS DISTINCT FROM 'proprietary'
               GROUP BY m.item, nn.kind, nn.graph ORDER BY max(m.w) DESC NULLS LAST, m.item""",
            (skill, list(visible(graph)), list(visible(graph))),
        )
        rows = [dict(r) for r in cur.fetchall()]
        keep = [r for r in rows if r["kind"] == "note"][:notes] + [r for r in rows if r["kind"] == "resource"][:resources]
        ids = [r["id"] for r in keep]
        names: dict[str, dict] = {}
        if ids:
            cur.execute(
                """SELECT n.id, n.name, n.pages, left(n.note_text, %s) AS text FROM kg_notes n WHERE n.id = ANY(%s)""",
                (max(text_chars, 0), ids))
            names.update({r["id"]: dict(r) for r in cur.fetchall()})
            cur.execute("SELECT id, name, url, licence, role FROM kg_resources WHERE id = ANY(%s)", (ids,))
            names.update({r["id"]: dict(r) for r in cur.fetchall()})
    srcs = sources.sources_of(ids)
    out = {"notes": [], "resources": [], "sources": []}
    for r in keep:
        d = {**names.get(r["id"], {"id": r["id"]}), "rank": float(r["w"] or 0.0), "graph": r["graph"],
             "sources": [srcs[r["id"]]]}
        if r["kind"] == "note":
            d["pages"] = [int(p) for p in (d.get("pages") or [])]
            if not text_chars:
                d.pop("text", None)
            out["notes"].append(d)
        else:
            d["url"] = srcs[r["id"]]["url"]  # a dev-only document's link stays hidden
            out["resources"].append(d)
    out["sources"] = sources.flatten([s for d in out["notes"] + out["resources"] for s in d["sources"]])
    return out


def source_of(item_id: str) -> dict:
    """A question: its document, exam, year and number. A note: its document and pages. A resource: URL and licence.
    A derived question: the notes it was made from (`from`)."""
    return sources.source_of(item_id)


def prereqs(graph: str, skill: str, depth: int = 3) -> list[dict]:
    """Skills this one needs, walked down `requires` with recursive SQL, nearest first."""
    with db.cursor() as cur:
        cur.execute(
            """WITH RECURSIVE r(skill, depth, path) AS (
                 SELECT e.dst, 1, ARRAY[e.src, e.dst] FROM kg_edges e
                   JOIN kg_nodes n ON n.id = e.dst AND n.kind = 'skill' AND n.graph = ANY(%(g)s)
                   WHERE e.src = %(s)s AND e.type = 'requires'
                 UNION ALL
                 SELECT e.dst, r.depth + 1, r.path || e.dst FROM r
                   JOIN kg_edges e ON e.src = r.skill AND e.type = 'requires'
                   JOIN kg_nodes n ON n.id = e.dst AND n.kind = 'skill' AND n.graph = ANY(%(g)s)
                   WHERE r.depth < %(d)s AND e.dst <> ALL(r.path))
               SELECT r.skill AS id, k.name, nn.graph, min(r.depth) AS depth
               FROM r JOIN kg_skills k ON k.id = r.skill JOIN kg_nodes nn ON nn.id = r.skill AND nn.kind = 'skill'
               GROUP BY r.skill, k.name, nn.graph ORDER BY min(r.depth), r.skill""",
            {"g": list(visible(graph)), "s": skill, "d": depth},
        )
        return [{**dict(r), "rank": 1.0 / r["depth"]} for r in cur.fetchall()]


def goal_skills(graph: str, goal: str) -> list[dict]:
    """The visible skills a goal `needs`, with their weights."""
    with db.cursor() as cur:
        cur.execute(
            """SELECT e.dst AS id, k.name, ns.graph, e.w AS weight FROM kg_edges e
               JOIN kg_nodes ng ON ng.id = e.src AND ng.kind = 'goal' AND ng.graph = ANY(%(graphs)s)
               JOIN kg_skills k ON k.id = e.dst JOIN kg_nodes ns ON ns.id = e.dst AND ns.kind = 'skill'
               WHERE e.src = %(goal)s AND e.type = 'needs' AND ns.graph = ANY(%(graphs)s)
               ORDER BY e.w DESC NULLS LAST, e.dst""",
            {"graphs": list(visible(graph)), "goal": goal},
        )
        return [{**dict(r), "weight": float(r["weight"] or 0.0), "rank": float(r["weight"] or 0.0)} for r in cur.fetchall()]


def skill_courses(graph: str, skill: str) -> list[dict]:
    """The courses whose topic tree holds the skill (the `kg_node_courses` view)."""
    with db.cursor() as cur:
        cur.execute(
            """SELECT DISTINCT coalesce(c.course_code, c.id) AS course_code, c.name, nc.graph
               FROM kg_node_courses v JOIN kg_courses c ON c.id = v.course_id
               JOIN kg_nodes nc ON nc.id = c.id AND nc.kind = 'course'
               JOIN kg_nodes ns ON ns.id = v.node_id AND ns.graph = ANY(%s)
               WHERE v.node_id = %s AND nc.graph = ANY(%s) ORDER BY 1""",
            (list(visible(graph)), skill, list(visible(graph))),
        )
        return [dict(r) for r in cur.fetchall()]


# ---------------- kind B: hybrid search (step 6) ----------------
# Word match and meaning match each give a ranked list; Reciprocal Rank Fusion adds 1 / (k + rank) from each and sorts
# by the total. The vector half joins in only when EMBEDDING_MODEL is set and kg_vectors holds that model; until then
# (first start, no key, an outage) both functions run on word match alone.

FTS_CONFIG = "english"  # settled by evals/sources/fts_settle.py on 1.1; the gold-set sweep can override it
FTS_MODE = "any"        # "any": match any word, ranked by how many match; "all": every word required
RRF_K = 30              # the 2026-11-19 sweep: at large@256, k=30 found 2 more right notes of 42 than k=60, never fewer; the 768 rerun confirmed k=30 (I-405, "Rerun at 768")
KEEP_SKILLS = 10        # skills kept from the first search; the sweep reached 95% at 6 and 97.6% at 18 (large@256); k=30 also held in the 768 rerun (I-405, "Rerun at 768")
POOL = 50               # candidates taken from each list before fusing
_WORD = re.compile(r"[a-z0-9]+")


def _tsquery(text: str, mode: str) -> str:
    words = list(dict.fromkeys(w for w in _WORD.findall(text.lower()) if len(w) > 1))
    return (" | " if mode == "any" else " & ").join(words)


def rrf(lists: list[list[str]], k: int = RRF_K) -> list[tuple[str, float]]:
    """Fuse ranked id lists: each id scores the sum of 1 / (k + rank) over the lists it is in (rank from 1)."""
    score: dict[str, float] = {}
    for ids in lists:
        for i, x in enumerate(ids, 1):
            score[x] = score.get(x, 0.0) + 1.0 / (k + i)
    return sorted(score.items(), key=lambda t: (-t[1], t[0]))


def question_vector(text: str):
    """(model, vector) for the question, or None: no model set, no vectors loaded for it yet or still being made, or
    the call failed."""
    from kb import vectors
    model = vectors.model_key()
    if not model or model in vectors.building:
        return None
    with db.cursor() as cur:
        cur.execute("SELECT EXISTS (SELECT 1 FROM kg_vectors WHERE model = %s) AS x", (model,))
        if not cur.fetchone()["x"]:
            return None
    return vectors.query_vector(text)


def _vector_ids(cur, qv, graphs, kinds, n=POOL, within=None) -> list[str]:
    if not qv:
        return []
    model, vec = qv
    cur.execute(
        """SELECT v.item_id FROM kg_vectors v JOIN kg_nodes n ON n.id = v.item_id
           WHERE v.model = %s AND n.graph = ANY(%s) AND n.kind = ANY(%s) AND (%s::text[] IS NULL OR v.item_id = ANY(%s))
             AND (n.kind <> 'resource' OR NOT EXISTS (
                 SELECT 1 FROM kg_resources r WHERE r.id = n.id AND r.licence IN ('link_only', 'proprietary')))
           ORDER BY v.embedding <=> %s::halfvec, v.item_id LIMIT %s""",
        (model, list(graphs), list(kinds), within, within, vec, n))
    return [r["item_id"] for r in cur.fetchall()]


def _part_note_ids(cur, qv, graphs, n=POOL, within=None) -> list[str]:
    """Notes ordered by their best part's distance to the question (kg_part_vectors, migration 014). A long note is
    found by the piece that answers; notes without parts are only in the other lists."""
    if not qv:  # None or False: no question vector
        return []
    model, vec = qv
    cur.execute(
        """SELECT p.note_id FROM kg_part_vectors p JOIN kg_nodes n ON n.id = p.note_id
           WHERE p.model = %s AND n.graph = ANY(%s) AND (%s::text[] IS NULL OR p.note_id = ANY(%s))
           GROUP BY p.note_id ORDER BY min(p.embedding <=> %s::halfvec), p.note_id LIMIT %s""",
        (model, list(graphs), within, within, vec, n))
    return [r["note_id"] for r in cur.fetchall()]


# Keyword half: tech-1's find_nodes (2.5 89391be), over kg_search_rows' L1/L2/L3 rows. Each row's own name is weight A,
# aliases B, parent or child names C; the rank adds a name fit, so a query that is a topic's name finds that topic
# before longer skill names that contain it. NODE_RANK is rank_fit2 in evals/sources/levels_eval.py.
NODE_RANK = "ts_rank(r.v, q.q) + 2 * ts_rank(r.nv, q.q, 2)"
_NODE_WORDS = """
SELECT r.item_id AS id, r.level, {rank} AS rank FROM (
  SELECT item_id, level, to_tsvector('{cfg}', name) AS nv,
         setweight(to_tsvector('{cfg}', name), 'A') || setweight(to_tsvector('{cfg}', coalesce(aliases, '')), 'B')
         || setweight(to_tsvector('{cfg}', coalesce({c}, '')), 'C') AS v
  FROM kg_search_rows WHERE level IS NOT NULL AND graph = ANY(%(g)s)) r, (SELECT to_tsquery('{cfg}', %(q)s) AS q) q
WHERE r.v @@ q.q ORDER BY rank DESC, r.level DESC, r.item_id LIMIT %(k)s"""


def find_nodes(graph: str | list[str], text: str, limit: int = 10, config: str | None = None, mode: str | None = None,
               k: int = RRF_K, qv=None, lists: bool = False) -> list[dict] | dict:
    """Courses/areas (level 1), topics (2) and skills (3) matching the text, one ranked list, so a student never picks a
    level. Word match (find_nodes' weighted rows) and vector match over the same rows, fused by RRF; with no vectors the
    rank is the word rank. Each row: id, level, kind, graph, name, rank. `graph` may be a list (R1): rows merge by rank.
    qv: the question's vector; None embeds it here, False searches by words only.
    lists=True returns {hits, words, vec}, the two ranked id lists beside the fused rows, for a caller that fuses a
    third one (kb.ground); a list of graphs is then searched as one set, so ranks run across them."""
    if qv is None:
        qv = question_vector(text or "") or False  # once: a failed call is not retried per graph
    if isinstance(graph, (list, tuple)) and not lists:
        return merge([find_nodes(g, text, limit, config, mode, k, qv) for g in graph], limit)
    config, mode = config or FTS_CONFIG, mode or FTS_MODE
    if config not in ("english", "simple"):
        raise ValueError(config)
    graphs = list(dict.fromkeys(v for g in ([graph] if isinstance(graph, str) else graph) for v in visible(g)))
    q = _tsquery(text or "", mode)
    with db.cursor() as cur:
        words = []
        if q:
            cur.execute(_NODE_WORDS.format(cfg=config, rank=NODE_RANK, c="ctx"), {"g": graphs, "q": q, "k": POOL})
            words = [(r["id"], float(r["rank"])) for r in cur.fetchall()]
        vec = _vector_ids(cur, qv, graphs, ("skill", "topic", "course", "area"))
    word_ids = [i for i, _ in words]
    hits = node_rows((rrf([word_ids, vec], k) if vec else words)[:limit])
    return {"hits": hits, "words": word_ids, "vec": vec} if lists else hits


def node_rows(scored: list[tuple[str, float]]) -> list[dict]:
    """find_nodes rows for (id, rank) pairs, in their order; an id that is not a course, topic or skill is left out."""
    if not scored:
        return []
    with db.cursor() as cur:
        cur.execute("SELECT item_id AS id, level, kind, graph, name FROM kg_search_rows "
                    "WHERE level IS NOT NULL AND item_id = ANY(%s)", ([i for i, _ in scored],))
        info = {r["id"]: dict(r) for r in cur.fetchall()}
    return [{**info[i], "rank": sc} for i, sc in scored if i in info]


def skills_under(graph: str | list[str], node: str) -> list[str]:
    """The skills (L3) under a course, area or topic, in id order; a skill gives itself."""
    graphs = sorted({v for g in ([graph] if isinstance(graph, str) else graph) for v in visible(g)})
    # shortcut: id order, as Postgres holds no syllabus order (graph.json sorts its edges); add one if a course-level
    # question should start at the course's first topic
    with db.cursor() as cur:  # 2 hops: L1 > L2 > L3 (three levels since 4.1 ad05f34)
        cur.execute("""WITH RECURSIVE down (id, d) AS (SELECT %s::text, 0 UNION
                         SELECT e.src, d.d + 1 FROM down d JOIN kg_edges e ON e.dst = d.id AND e.type = 'part_of'
                         WHERE d.d < 2)
                       SELECT DISTINCT n.id FROM down JOIN kg_nodes n ON n.id = down.id AND n.kind = 'skill'
                       WHERE n.graph = ANY(%s) ORDER BY n.id""", (node, graphs))
        return [r["id"] for r in cur.fetchall()]


def resolve(graph: str | list[str], text: str, limit: int = 20, qv=None, k: int = RRF_K) -> dict | None:
    """What the student's words name, at any level, and the skills it stands for: {id, level, kind, graph, name, rank,
    skills}. A skill stands for itself; a topic or course for the skills under it, the ones the search also found
    first, then the rest in id order. None when nothing matches."""
    return resolve_hits(graph, find_nodes(graph, text, POOL, k=k, qv=qv), limit)


def resolve_hits(graph: str | list[str], hits: list[dict], limit: int = 20) -> dict | None:
    """resolve, from find_nodes rows already in hand: the first row and the skills it stands for."""
    if not hits:
        return None
    top = hits[0]
    under = skills_under(graph, top["id"])
    inside = set(under)
    matched = [h["id"] for h in hits if h["level"] == 3 and h["id"] in inside]
    return {**top, "skills": list(dict.fromkeys(matched + under))[:limit]}


def find_skill(graph: str | list[str], text: str, qv=None) -> str | None:
    """The one skill the words name: through `resolve`, so a topic's name gives that topic's best skill."""
    hit = resolve(graph, text, 1, qv=qv)
    return hit["skills"][0] if hit and hit["skills"] else None


def _scope(cur, graphs: list[str], skills: list[str]) -> list[str]:
    """The notes and resources around these skills, in one recursive query: the skills, their prerequisites (two steps),
    the other skills of their parent topics, and every note or resource that covers any of them (or a same_as twin)."""
    cur.execute(
        """WITH RECURSIVE seed AS (SELECT unnest(%(s)s::text[]) AS id),
           pre(id, d) AS (SELECT id, 0 FROM seed
                          UNION SELECT e.dst, pre.d + 1 FROM pre JOIN kg_edges e ON e.src = pre.id AND e.type = 'requires'
                          WHERE pre.d < 2),
           par AS (SELECT e.dst AS id FROM seed JOIN kg_edges e ON e.src = seed.id AND e.type = 'part_of'
                   JOIN kg_nodes t ON t.id = e.dst AND t.kind IN ('topic', 'area')),
           sk AS (SELECT id FROM pre
                  UNION SELECT e.src FROM par JOIN kg_edges e ON e.dst = par.id AND e.type = 'part_of'
                  JOIN kg_nodes s ON s.id = e.src AND s.kind = 'skill')
           SELECT DISTINCT m.item FROM sk JOIN kg_skill_material m ON m.skill = sk.id AND m.type = 'covers'
           JOIN kg_nodes n ON n.id = m.item AND n.kind IN ('note', 'resource') AND n.graph = ANY(%(g)s)
           ORDER BY 1""",
        {"s": skills, "g": graphs})
    return [r["item"] for r in cur.fetchall()]


def scope_of(graph: str | list[str], skills: list[str]) -> list[str]:
    """The material ids `passages` would search for these skills; empty when none of them has linked material."""
    graphs = list(dict.fromkeys(g for x in ([graph] if isinstance(graph, str) else graph) for g in visible(x)))
    if not skills:
        return []
    with db.cursor() as cur:
        return _scope(cur, graphs, skills)


def _skills_of(graph, hits: list[dict]) -> list[str]:
    """Skill ids from find_nodes rows: a topic or course stands for its skills (skills_under)."""
    ids: list[str] = []
    for h in hits:
        ids += [h["id"]] if h["level"] == 3 else skills_under(graph, h["id"])
    return list(dict.fromkeys(ids))


def _external_passages(graphs: list[str], text: str, skills: list[str] | None, k: int,
                       approved_only: bool) -> list[dict]:
    query = _tsquery(text, FTS_MODE)
    if not query or not graphs or k < 1:
        return []
    with db.cursor() as cur:
        cur.execute(
            """WITH needle AS (SELECT to_tsquery('english', %(q)s) AS q)
               SELECT p.passage, ts_rank_cd(p.tsv, needle.q, 32) AS rank, linked.skills, linked.public_url
               FROM kg_external_passages p CROSS JOIN needle
               JOIN LATERAL (
                   SELECT array_agg(DISTINCT e.dst ORDER BY e.dst) AS skills,
                          bool_or(NOT coalesce(d.dev_only, false)) AS public_url
                   FROM documents d JOIN kg_resources r ON r.document_id = d.id AND r.role = 'teach'
                   JOIN kg_nodes n ON n.id = r.id AND n.graph = p.graph
                   JOIN kg_edges e ON e.src = r.id AND e.type = 'covers'
                   WHERE d.sha256 = p.source_sha256 AND e.dst = ANY(p.skill_ids)
                     AND coalesce(r.licence, '') NOT IN ('link_only', 'internal_only', 'proprietary')
                     AND (%(skills)s::text[] IS NULL OR e.dst = ANY(%(skills)s))
                     AND (NOT %(approved)s OR (
                         p.passage->>'source_review' = 'approved'
                         AND (p.passage->'approved_skill_ids') ? e.dst))
               ) linked ON linked.skills IS NOT NULL
               WHERE p.graph = ANY(%(graphs)s) AND p.tsv @@ needle.q
                 AND p.passage->>'kind' = 'ext_chunk'
                 AND p.passage->>'status' IN ('ship', 'ship_nc')
                 AND p.passage->>'licence' NOT IN ('link_only', 'internal_only', 'proprietary')
               ORDER BY rank DESC, p.graph, p.id LIMIT %(k)s""",
            {"q": query, "graphs": graphs, "skills": skills, "k": k, "approved": approved_only},
        )
        return [{**row["passage"], "skill_ids": row["skills"], "rank": float(row["rank"]),
                 "url": row["passage"].get("url") if row["public_url"] else None}
                for row in cur.fetchall()]


def figure_passages(graphs: list[str], *, skill_id: str | None = None, passage_id: str | None = None,
                    k: int = 1) -> list[dict]:
    """Look up approved internal figure metadata by an exact skill or passage ID, without an embedding."""
    if not figures.enabled() or bool(skill_id) == bool(passage_id) or k < 1:
        return []
    allowed = list(dict.fromkeys(g for graph in graphs for g in visible(graph)))
    if not allowed:
        return []
    with db.cursor() as cur:
        cur.execute(
            """SELECT p.passage
               FROM kg_external_passages p
               WHERE p.graph = ANY(%(graphs)s)
                 AND p.provenance = 'internal'
                 AND p.passage->>'kind' = 'figure'
                 AND p.passage->'reviewed' = 'true'::jsonb
                 AND ((%(skill)s::text IS NOT NULL AND %(skill)s = ANY(p.skill_ids))
                   OR (%(passage)s::text IS NOT NULL
                       AND (p.id = %(passage)s OR p.passage->>'passage_id' = %(passage)s)))
               ORDER BY p.graph, p.id""",
            {"graphs": allowed, "skill": skill_id, "passage": passage_id},
        )
        rows = [r["passage"] for r in cur.fetchall()]
    return [r for r in rows if figures.reviewed_internal(r)][:k]


def passages(graph: str | list[str], text: str, skills: list[str] | None = None, k: int = 5, answer: str = "",
             keep: int = KEEP_SKILLS, rrf_k: int = RRF_K, text_chars: int = 4000, qv=None, widen: bool = True, *,
             external_only: bool = False, approved_only: bool = False) -> list[dict]:
    """The notes and resources that answer `text`, best first, each with its Source and the page it cites.
    1. No skills given: find_nodes first (keep the top `keep`; a topic or course stands for its skills).
    2. Widen with one recursive query (_scope), inside the graph rules (cs and me reach common).
    3. Rank only that scope: word match, vector match and note-part vector match fused by RRF; the question's vector
       is reused, no new call.
    4. Each note cites the page of its best-matching part (cite_pages: the answer first, then the question; by words:
       on the 38 gold rows part vectors picked the right page less often, 14 of 28 against 17).
    5. Skills given but no material linked to them (empty scope): `widen` True searches the whole of the visible graphs,
       each row marked `in_scope` False; `widen` False returns [] (T226: ground() reports it as `no_scope`).
    `qv` is a (model, vector) the caller already has for this text (the turn's one embedding); without it, it's made here."""
    graphs = list(dict.fromkeys(g for x in ([graph] if isinstance(graph, str) else graph) for g in visible(x)))
    if external_only:
        return _external_passages(graphs, text or "", skills, k, approved_only)
    if qv is None:  # False: already tried, words only (no second call)
        qv = question_vector(text or "") or False
    q = _tsquery(text or "", FTS_MODE)
    with db.cursor() as cur:
        if skills is None:
            hits = find_nodes(graph if isinstance(graph, str) else list(graph), text, keep, qv=qv, k=rrf_k)
            skills = _skills_of(graph, hits)
        scope = _scope(cur, graphs, skills) if skills else []
        if skills and not scope and not widen:
            return []
        within = scope or None
        words = []
        if q:
            cur.execute(
                """SELECT id FROM (
                     SELECT k.id, ts_rank_cd(k.tsv, q) AS r FROM kg_notes k JOIN kg_nodes n ON n.id = k.id,
                            to_tsquery('english', %(q)s) q
                     WHERE k.tsv @@ q AND n.graph = ANY(%(g)s) AND (%(w)s::text[] IS NULL OR k.id = ANY(%(w)s))
                     UNION ALL
                     SELECT x.id, ts_rank_cd(x.tsv, q) FROM kg_resources x JOIN kg_nodes n ON n.id = x.id,
                            to_tsquery('english', %(q)s) q
                     WHERE x.tsv @@ q AND n.graph = ANY(%(g)s)
                       AND coalesce(x.licence, '') NOT IN ('link_only', 'proprietary') AND (%(w)s::text[] IS NULL OR x.id = ANY(%(w)s))) t
                   ORDER BY r DESC, id LIMIT %(n)s""",
                {"q": q, "g": graphs, "w": within, "n": POOL})
            words = [r["id"] for r in cur.fetchall()]
        fused = rrf([words, _vector_ids(cur, qv, graphs, ("note", "resource"), within=within),
                     _part_note_ids(cur, qv, graphs, within=within)], rrf_k)[:k]
        ids = [i for i, _ in fused]
        rows = {}
        if ids:
            cur.execute("""SELECT n.id, n.kind, n.graph, coalesce(k.name, x.name) AS name, left(k.note_text, %s) AS text,
                                  x.licence FROM kg_nodes n LEFT JOIN kg_notes k ON k.id = n.id
                           LEFT JOIN kg_resources x ON x.id = n.id WHERE n.id = ANY(%s)""", (text_chars, ids))
            rows = {r["id"]: dict(r) for r in cur.fetchall()}
    srcs = sources.sources_of(ids)
    out = []
    for i, sc in fused:
        r, s = rows[i], dict(srcs[i])
        if r["kind"] == "note":
            r["pages"] = cite_pages(i, text, answer)
            if s["recorded"] and r["pages"]:
                s["pages"] = r["pages"]
                s["label"] = " ".join(x for x in (s["course_code"], "notes") if x) + " · " + sources.pages_text(r["pages"])
        else:
            r.pop("text", None)
        r["url"] = s["url"]
        out.append({**r, "rank": sc, "in_scope": bool(scope), "sources": [s]})
    return out


# ---------------- step 4: the page a note citation names ----------------

def cite_pages(note_id: str, question: str = "", answer: str = "") -> list[int]:
    """The pages of the note's part that best matches the answer (it reuses the note's wording), else the question;
    the note's whole page range when it has no parts or nothing matches. Word match only: no model call, no vectors."""
    with db.cursor() as cur:
        for text in (answer, question):
            q = _tsquery(text or "", "any")
            if not q:
                continue
            cur.execute("""SELECT pages FROM kg_note_parts, to_tsquery('english', %s) q
                           WHERE note_id = %s AND tsv @@ q ORDER BY ts_rank_cd(tsv, q) DESC, ord LIMIT 1""", (q, note_id))
            r = cur.fetchone()
            if r:
                return list(r["pages"])
        cur.execute("SELECT pages FROM kg_notes WHERE id = %s", (note_id,))
        r = cur.fetchone()
    return [int(p) for p in (r["pages"] or [])] if r else []
