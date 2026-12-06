"""Kind A retrieval over the seed graphs (tech-1's kg-retrieval-plan S3), plus 1.1's R1 graph choice, L6, L7 and L8.

Signatures follow S3, so tech-1 can lift this module into `kb/src/kb/retrieve.py`. `graph` is required on every
function, with no default. A programme graph sees its own rows plus `common`; `founder` and `design` see only
themselves. Every result carries a `graph` tag (the graph that owns the row) and a Source (R4, see sources.py).
"""

from __future__ import annotations

import json
import logging
import re
from functools import lru_cache

from prototype.api import db, sources
from prototype.api.config import ROOT

GRAPHS = db.GRAPHS
VISIBLE = {"common": ("common",), "cs": ("cs", "common"), "me": ("me", "common"),
           "econ": ("econ", "common"), "founder": ("founder",), "design": ("design",), "upsc": ("upsc",)}

# Foreign-key indexes S3 asks for, for tech-1. IF NOT EXISTS, so migrate() can run it every start.
SCHEMA = """
CREATE INDEX IF NOT EXISTS kg_questions_stem_id ON kg_questions (stem_id);
CREATE INDEX IF NOT EXISTS kg_notes_document_id ON kg_notes (document_id);
CREATE INDEX IF NOT EXISTS kg_resources_document_id ON kg_resources (document_id);
CREATE INDEX IF NOT EXISTS kg_question_sources_document_id ON kg_question_sources (document_id);
"""


def visible(graph: str) -> tuple[str, ...]:
    try:
        return VISIBLE[graph]
    except KeyError:
        raise ValueError(f"unknown graph {graph!r}; one of {', '.join(GRAPHS)}") from None


# ---------------- R1: which graphs a student uses ----------------

_ME = re.compile(r"\bmech|^\s*me\s*$|\bB\.?Tech\.?\s+(in\s+)?ME\b", re.I)
_ECON = re.compile(r"\beconomics\b|^\s*econ\s*$", re.I)


ENGINE_GOALS = {"GOAL_SDE": "goal_software_engineer", "GOAL_AI": "goal_ai_engineer", "GOAL_FOUNDER": "goal_founder",
                "GOAL_DESIGNER": "goal_designer", "GOAL_GATE_CS": "goal_gate_cs",
                "GOAL_QUANT": "goal_quant", "GOAL_CIVIL_SERVICES": "goal_upsc",
                "GOAL_HIGHER_STUDIES": "goal_ms",  # same cs-graph goal as the MS path
                # No finance goal node exists; goal_quant is the nearest (cs graph: maths, probability, markets).
                "GOAL_FINANCE": "goal_quant"}  # the engine's goal ids -> the graph's goal nodes


@lru_cache(maxsize=64)
def goal_graph(goal_id: str) -> str | None:
    goal_id = ENGINE_GOALS.get(goal_id, goal_id)
    with db.cursor() as cur:
        cur.execute("SELECT graph FROM kg_nodes WHERE id = %s AND kind = 'goal'", (goal_id,))
        r = cur.fetchone()
    return r["graph"] if r else None


_CS_LIKE = re.compile(r"comput|cs|cse|it|information|software|data|ai|electr|ece|ee|communication", re.I)
_warned: set[str] = set()


def programme_graph_covered(programme: str | None) -> bool:
    """False when the programme only reaches the cs graph by fallback (no graph of its own, not CS/IT/ECE/EE-like)."""
    if not programme:
        return True  # nothing declared: cs is the plain default
    return bool(_ME.search(programme) or _ECON.search(programme) or _CS_LIKE.search(programme))


def programme_graph(programme: str | None) -> str:
    """Mechanical and Economics have their own programme graphs. Other profiles default to CS."""
    if programme and _ME.search(programme):
        return "me"
    if programme and _ECON.search(programme):
        return "econ"
    if not programme_graph_covered(programme) and programme not in _warned:
        _warned.add(programme)  # log once per programme
        logging.getLogger(__name__).info("programme %r has no graph of its own; falling back to cs", programme)
    return "cs"


def graphs_for(student) -> list[str]:
    """R1. The programme and each goal select their own graph. Merged by rank by `merge`.
    A CS student with a founder goal: ['cs', 'founder']. A Mechanical student with a Software or AI goal
    (D016): ['me', 'cs']. `student` is a dict or object with `programme` and `goal_id` (or `goal_ids`)."""
    get = (lambda k: student.get(k)) if isinstance(student, dict) else (lambda k: getattr(student, k, None))
    out = [programme_graph(get("programme"))]
    goals = list(get("goal_ids") or [])
    if get("goal_id"):
        goals.insert(0, get("goal_id"))
    for g in goals:
        gg = goal_graph(g)
        if gg and gg not in out:
            out.append(gg)
    return out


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


# ---------------- S3 functions ----------------

def questions_for(graph: str, skill: str, difficulty: tuple[int, int] = (0, 10), exclude: list[str] | None = None,
                  limit: int = 10, with_sources: bool = True, *, return_check: bool = False,
                  item_id: str | None = None, source_kinds: tuple[str, ...] | None = None) -> list[dict]:
    """Questions that test the skill or its `same_as` duplicates, by edge weight, then closeness to the wanted difficulty.
    A question flagged needs_figure is never served (R-039). Return checks require a trusted, active question
    directly testing the offered skill in the goal's own graph. An optional source filter applies before ranking."""
    lo, hi = difficulty
    mid = (lo + hi) / 2
    graphs = [graph] if return_check else list(visible(graph))
    kinds = list(source_kinds) if source_kinds is not None else None
    with db.cursor() as cur:
        cur.execute(
            """SELECT q.id, q.format, q.question_text AS text, q.difficulty, q.source, nq.graph, max(m.w) AS w
               FROM kg_skill_material m
               JOIN kg_questions q ON q.id = m.item AND q.kind = 'question' AND NOT q.needs_figure
               JOIN kg_nodes nq ON nq.id = q.id AND nq.kind = 'question'
               JOIN kg_nodes ns ON ns.id = m.skill AND ns.kind = 'skill'
               WHERE m.skill = %s AND m.type = 'tests' AND nq.graph = ANY(%s) AND ns.graph = ANY(%s)
                 AND q.id <> ALL(%s) AND (q.difficulty IS NULL OR q.difficulty BETWEEN %s AND %s)
                 AND (%s::text IS NULL OR q.id = %s)
                 AND (%s::text[] IS NULL OR q.source = ANY(%s::text[]))
                 AND (NOT %s OR (
                   q.format IN ('mcq', 'msq', 'numeric')
                   AND q.trust IN ('machine-checked', 'person-checked', 'calibrated')
                   AND q.bank_version = (SELECT max(version) FROM bank_releases)
                   AND EXISTS (SELECT 1 FROM kg_edges e WHERE e.src = q.id AND e.type = 'tests' AND e.dst = m.skill)
                   AND NOT EXISTS (SELECT 1 FROM p1_retired_questions retired WHERE retired.question_id = q.id)
                 ))
               GROUP BY q.id, q.format, q.question_text, q.difficulty, q.source, nq.graph
               ORDER BY max(m.w) DESC NULLS LAST, abs(coalesce(q.difficulty, %s) - %s), q.id
               LIMIT %s""",
            (skill, graphs, graphs, list(exclude or []), lo, hi, item_id, item_id, kinds, kinds, return_check, mid, mid, limit),
        )
        rows = [dict(r) for r in cur.fetchall()]
    srcs = sources.sources_of([r["id"] for r in rows]) if with_sources else {}
    for r in rows:
        w = float(r.pop("w") or 0.0)
        r["rank"] = w - 0.001 * abs((r["difficulty"] if r["difficulty"] is not None else mid) - mid)
        if with_sources:
            r["sources"] = [srcs[r["id"]]]
    return rows


@lru_cache(maxsize=1)
def resource_solutions() -> dict:
    path = ROOT / "seed_data" / "resource_solutions.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def skill_materials(graph: str, skill: str, notes: int = 3, resources: int = 3, text_chars: int = 0) -> dict:
    """Notes (with pages) and resources (with URL and licence) for a skill, by `covers` weight. `sources` lists each once."""
    with db.cursor() as cur:
        cur.execute(
            """SELECT m.item AS id, max(m.w) AS w, nn.kind, nn.graph
               FROM kg_skill_material m JOIN kg_nodes nn ON nn.id = m.item
               JOIN kg_nodes ns ON ns.id = m.skill AND ns.kind = 'skill'
               WHERE m.skill = %s AND m.type = 'covers' AND nn.kind IN ('note', 'resource')
                 AND nn.graph = ANY(%s) AND ns.graph = ANY(%s)
               GROUP BY m.item, nn.kind, nn.graph ORDER BY max(m.w) DESC NULLS LAST, m.item""",
            (skill, list(visible(graph)), list(visible(graph))),
        )
        rows = [dict(r) for r in cur.fetchall()]
        keep = [r for r in rows if r["kind"] == "note"][:notes] + [r for r in rows if r["kind"] == "resource"][:resources]
        ids = [r["id"] for r in keep]
        names: dict[str, dict] = {}
        if ids:
            cur.execute(
                """SELECT n.id, n.name, left(n.note_text, %s) AS text FROM kg_notes n WHERE n.id = ANY(%s)""",
                (max(text_chars, 0), ids))
            names.update({r["id"]: dict(r) for r in cur.fetchall()})
            cur.execute("SELECT id, name, url, licence, role, solution_sha256 FROM kg_resources WHERE id = ANY(%s)", (ids,))
            names.update({r["id"]: dict(r) for r in cur.fetchall()})
    srcs = sources.sources_of(ids)
    out = {"notes": [], "resources": [], "sources": []}
    for r in keep:
        d = {**names.get(r["id"], {"id": r["id"]}), "rank": float(r["w"] or 0.0), "graph": r["graph"],
             "sources": [srcs[r["id"]]]}
        if r["kind"] == "note":
            d["pages"] = srcs[r["id"]]["pages"]
            if not text_chars:
                d.pop("text", None)
            out["notes"].append(d)
        else:
            d["url"] = srcs[r["id"]]["url"]  # a dev-only document's link stays hidden
            solution_sha = d.pop("solution_sha256", None)
            solution = resource_solutions().get(solution_sha) if solution_sha else None
            if solution:
                d["solution"] = dict(solution)
                solution_source = sources.blank("resource", r["graph"])
                solution_source.update(
                    label=f"Solution · {solution['title']}", url=solution["url"],
                    licence=solution["licence"], recorded=True, doc_sha=solution_sha,
                )
                d["sources"].append(solution_source)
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
    """The skills a goal `needs`, with their weights."""
    with db.cursor() as cur:
        cur.execute(
            """SELECT e.dst AS id, k.name, ns.graph, e.w AS weight FROM kg_edges e
               JOIN kg_nodes ng ON ng.id = e.src AND ng.kind = 'goal' AND ng.graph = ANY(%s)
               JOIN kg_skills k ON k.id = e.dst JOIN kg_nodes ns ON ns.id = e.dst AND ns.kind = 'skill'
               WHERE e.src = %s AND e.type = 'needs' ORDER BY e.w DESC NULLS LAST, e.dst""",
            (list(visible(graph)), goal),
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


# ---------------- L7: lookup by words, not the exact name ----------------

FTS_CONFIG = "english"  # settled by evals/sources/fts_settle.py; see its output
FTS_MODE = "any"        # "any": match any word, ranked by how many match; "all": every word required
_WORD = re.compile(r"[a-z0-9]+")
_EXACT_ALIAS = """EXISTS (SELECT 1 FROM unnest(k.aliases) AS a(alias)
                          WHERE lower(btrim(a.alias)) = lower(%(text)s))"""


def _tsquery(text: str, mode: str) -> str:
    words = list(dict.fromkeys(w for w in _WORD.findall(text.lower()) if len(w) > 1))
    return (" | " if mode == "any" else " & ").join(words)


def find_skills(graph: str | list[str], text: str, limit: int = 5, config: str | None = None, mode: str | None = None) -> list[dict]:
    """Full-text lookup over skill names and aliases. Exact aliases precede the other ranked matches."""
    if isinstance(graph, (list, tuple)):
        return merge([find_skills(g, text, limit, config, mode) for g in graph], limit)
    config, mode = config or FTS_CONFIG, mode or FTS_MODE
    if config not in ("english", "simple"):
        raise ValueError(config)
    q = _tsquery(text or "", mode)
    if not q:
        return []
    # Rank normalization (32) preserves relative order and lets exact aliases outrank incidental word matches.
    with db.cursor() as cur:
        cur.execute(
            f"""WITH d AS (
                  SELECT k.id, k.name, n.graph, {_EXACT_ALIAS} AS exact_alias,
                         setweight(to_tsvector('{config}', k.name), 'A')
                         || setweight(to_tsvector('{config}', coalesce(array_to_string(k.aliases, ' '), '')), 'B') AS v
                  FROM kg_skills k JOIN kg_nodes n ON n.id = k.id AND n.kind = 'skill' WHERE n.graph = ANY(%(graphs)s)),
                q AS (SELECT to_tsquery('{config}', %(query)s) AS q)
                SELECT d.id, d.name, d.graph, d.exact_alias::int + ts_rank_cd(d.v, q.q, 32) AS rank
                FROM d, q WHERE d.exact_alias OR d.v @@ q.q
                ORDER BY rank DESC, d.id LIMIT %(limit)s""",
            {"text": text.strip(), "graphs": list(visible(graph)), "query": q, "limit": limit},
        )
        return [{**dict(r), "rank": float(r["rank"])} for r in cur.fetchall()]


# ---------------- Search over all three levels: the kb version ----------------
# find_nodes, resolve and skills_under live in kb/src/kb/retrieve.py: L1/L2/L3 rows from the
# kg_search_rows view (kb/migrations/013_vectors.sql), keyword + vectors fused by RRF once vectors exist. kb reads
# through the prototype's per-thread cursor (kb.db.use_cursor), so both use the prototype's database.
from kb import db as _kb_db, retrieve as _kb  # noqa: E402

_kb_db.use_cursor(db.cursor)
find_nodes, resolve, skills_under = _kb.find_nodes, _kb.resolve, _kb.skills_under


def find_skill(graph: str | list[str], text: str, qv=None) -> str | None:
    """Resolve an explicit alias first, then search skills, topics and courses."""
    if query := (text or "").strip():
        requested = [graph] if isinstance(graph, str) else graph
        graphs = list(dict.fromkeys(g for requested_graph in requested for g in visible(requested_graph)))
        with db.cursor() as cur:
            cur.execute(
                f"""SELECT k.id FROM kg_skills k JOIN kg_nodes n ON n.id = k.id AND n.kind = 'skill'
                    WHERE n.graph = ANY(%(graphs)s) AND {_EXACT_ALIAS}
                    ORDER BY array_position(%(graphs)s, n.graph), k.id LIMIT 1""",
                {"graphs": graphs, "text": query},
            )
            if row := cur.fetchone():
                return row["id"]
    return _kb.find_skill(graph, text, qv=qv)


# ---------------- L6: course facts ----------------

_CODE = re.compile(r"\b([A-Za-z]{2,3}\d{3,4}|[A-Za-z]{2,3}X\d{2})\b")
_FILLER = set("a an the of to in for and or is are it its my me do does how many much what whats which about course courses "
              "credit credits semester sem type core elective compulsory tell please i".split())
NICKNAMES = {"dsa": "data structure", "algo": "algorithm", "daa": "algorithm", "algos": "algorithm", "ai": "artificial intelligence", "intro": "introduction",
             "os": "operating system", "dbms": "database"}  # hand-made, short; grows with the gold rows
_FACT = re.compile(r"\b(credits?|semester|sem|type|core|elective|compulsory|how many)\b", re.I)


@lru_cache(maxsize=1)
def _alias_map() -> dict[str, str]:
    """Real course codes a student types -> the graph's codes, when the (git-ignored) alias file is present."""
    p = ROOT / "experiments" / "prototype_1_3" / "data" / "real" / "course_alias.json"
    try:
        return {k.upper(): v for k, v in json.loads(p.read_text(encoding="utf-8")).items()}
    except (OSError, ValueError):
        return {}


def find_course(graph: str | list[str], text: str) -> dict | None:
    """A course the text names: by code (through the alias map), else by the longest course-name match."""
    graphs = list(dict.fromkeys(sum((list(visible(g)) for g in ([graph] if isinstance(graph, str) else graph)), [])))
    codes = [_alias_map().get(m.upper(), m.upper()) for m in _CODE.findall(text or "")]
    with db.cursor() as cur:
        for code in codes:
            cur.execute(
                """SELECT c.id, c.name, c.course_code, c.credits, c.semester, c.course_type, n.graph FROM kg_courses c
                   JOIN kg_nodes n ON n.id = c.id AND n.kind = 'course'
                   WHERE upper(coalesce(c.course_code, c.id)) = %s AND n.graph = ANY(%s)""",
                (code, graphs),
            )
            r = cur.fetchone()
            if r:
                return dict(r)
        words = [w for w in _WORD.findall((text or "").lower()) if w not in _FILLER]
        words = [x for w in words for x in NICKNAMES.get(w, w).split()]
        if not words:
            return None
        cur.execute(
            """SELECT c.id, c.name, c.course_code, c.credits, c.semester, c.course_type, n.graph
               FROM kg_courses c JOIN kg_nodes n ON n.id = c.id AND n.kind = 'course' WHERE n.graph = ANY(%s)""",
            (graphs,),
        )
        rows = [dict(r) for r in cur.fetchall()]
    best, best_score = None, 0.0
    for r in rows:
        name_words = [w for w in _WORD.findall(r["name"].lower()) if w not in _FILLER]
        initials = "".join(w[0] for w in name_words)
        hit = sum(1 for w in words if w in name_words or (len(w) >= 3 and w == initials))
        score = hit / max(len(words), 1) + hit / max(len(name_words), 1) * 0.1
        if hit and score > best_score:
            best, best_score = r, score
    return best if best_score >= 0.5 else None


def course_facts(graph: str | list[str], text: str) -> dict | None:
    """L6. {'course': row, 'text': one plain sentence, 'sources': [course Source]} when the text asks about a course's
    credits, semester or type; None otherwise (the caller carries on to its other intents)."""
    if not _FACT.search(text or ""):
        return None
    c = find_course(graph, text)
    if c is None:
        return None
    code = c["course_code"] or c["id"]
    credits = f"{float(c['credits']):g}" if c["credits"] is not None else None
    bits = []
    if credits:
        bits.append(f"{credits} credits")
    if c["semester"]:
        bits.append(f"taught in semester {c['semester']}")
    if c["course_type"]:
        bits.append(f"course type {c['course_type']}")
    if not bits:
        return None
    return {"course": c, "text": f"{code} ({c['name']}) is " + ", ".join(bits) + ".",
            "sources": [sources.course_source(c, c["graph"])]}


# ---------------- L8: past questions on a topic ----------------

_PAST = re.compile(r"\b(past|previous|old)\s+(year\s+)?(papers?|questions?|pyqs?)\b|\bpyqs?\b|\bquestions? from (past|previous)\b", re.I)


def asks_past_questions(text: str) -> bool:
    return bool(_PAST.search(text or ""))


def past_questions(graph: str | list[str], skill: str | list[str], limit: int = 6) -> list[dict]:
    """Past papers on a skill, or on several (a topic's): pyq, tutorial and assignment questions only, each with its
    exam and year as a Source."""
    graphs = [graph] if isinstance(graph, str) else list(graph)
    skills = [skill] if isinstance(skill, str) else list(skill)
    kinds = ("pyq", "tutorial", "assignment")
    rows = merge([questions_for(g, s, limit=limit, source_kinds=kinds) for g in graphs for s in skills])
    return rows[:limit]


# ---------------- Professor: the two facts-only intents (L6, L8) ----------------

def fact_answer(student, text: str) -> dict | None:
    """A reply for a course-fact question (L6) or a past-papers question (L8), or None to let the Professor route it.
    Code only: no model words these. {'intent', 'text', 'sources', 'cites'}."""
    graphs = graphs_for(student)
    if asks_past_questions(text):
        hit = resolve(graphs, re.sub(_PAST, " ", text))  # a topic's name gives questions on all its skills
        if not hit or not hit["skills"]:
            return {"intent": "past_questions", "sources": [], "cites": [],
                    "text": "I can't tell which topic you mean, so I won't guess. Name the topic and I'll look for past questions."}
        qs = past_questions(graphs, hit["skills"], 5)
        if not qs:
            return {"intent": "past_questions", "sources": [], "cites": [],
                    "text": f"I don't have past-paper questions on {hit['name']} on file."}
        srcs = sources.flatten([s for q in qs for s in q["sources"]])
        return {"intent": "past_questions", "sources": srcs, "cites": [],
                "text": f"Past questions on {hit['name']}: " + "; ".join(s["label"] for s in srcs) + ". Open the topic page to try them."}
    cf = course_facts(graphs, text)
    if cf:
        return {"intent": "course_facts", "text": cf["text"], "sources": cf["sources"], "cites": [cf["course"]["course_code"]]}
    return None


# ---------------- helpers the routes use ----------------

@lru_cache(maxsize=2048)
def _materials_cached(graphs: tuple[str, ...], skill: str, notes: int, resources: int) -> dict:
    per = [skill_materials(g, skill, notes, resources) for g in graphs]
    out = {"notes": merge([p["notes"] for p in per], notes), "resources": merge([p["resources"] for p in per], resources)}
    out["sources"] = sources.flatten([s for d in out["notes"] + out["resources"] for s in d["sources"]])
    return out


def materials_for(graphs: list[str], skill: str, notes: int = 3, resources: int = 3) -> dict:
    """`skill_materials` across a student's graphs (R1), merged by rank. Do not mutate the result: it is cached."""
    return _materials_cached(tuple(graphs), skill, notes, resources)


@lru_cache(maxsize=4096)
def skill_graph(skill: str) -> str | None:
    with db.cursor() as cur:
        cur.execute("SELECT graph FROM kg_nodes WHERE id = %s AND kind = 'skill'", (skill,))
        r = cur.fetchone()
    return r["graph"] if r else None


def door_embedder(call_type: str, timeout_s: float, max_chars: int):
    """kb's embeddings through the app's model door (audit 1 Dec, P1): logged, capped, redacted and counted like every
    other model call. Raises when the door gives nothing back (no model, the cap, a timeout, a wrong size), so kb stores
    nothing and its word path answers. None when there is no door, or the door is the fake (its vectors are 768 wide
    but keyed fake@768, not the seed's model): kb then calls LiteLLM itself, as before, and that is counted."""
    from prototype.api.llm import get_llm

    llm = get_llm()
    if llm is None:
        from prototype.api.llm import note_off

        note_off(call_type)  # T156: no door at all; kb embeds itself if it has a model, else word match
    if llm is None or llm.ds.llm_fake:
        return None

    def embed(texts: list[str]) -> list[list[float]]:
        r = llm.door.embed(texts, call_type=call_type, timeout_s=timeout_s, max_chars=max_chars)
        if r is None:
            raise RuntimeError("the model door returned no embedding (no model, the cap, a timeout or a wrong size)")
        return r.vectors

    return embed


def embed_on_start() -> dict:
    """First start, in a background thread: load the vectors seed for EMBEDDING_MODEL (seed_data/vectors/<model>/), then
    embed only the rows it lacks (an admin rename, a new skill) through the model door. Search runs on word match alone
    until vectors exist, so nothing waits on this; with no EMBEDDING_MODEL it does nothing. A failure is logged and
    counted, never raised."""
    import logging

    import psycopg

    from kb import vectors
    from prototype.api.config import get_p1_settings

    if not vectors.model_key():
        return {"model": None}
    vectors.door_embed = door_embedder("kb_query", vectors.query_timeout(), 2000)  # a student's question
    rows = door_embedder("kb_rows", 60.0, vectors.MAX_CHARS)  # graph rows: the full text kb keys them by
    if rows is None:
        from prototype.api import degraded

        degraded.note("embedding", "outside_door:no_model_door")
    try:
        with psycopg.connect(get_p1_settings().database_url) as conn:  # tuple rows: kb.vectors reads r[0]
            out = vectors.ensure(conn, embed=rows)
        logging.getLogger(__name__).info("vectors ready: %s", out)
        return out
    except Exception as e:  # noqa: BLE001  no key, provider down, over the cap: word match carries on
        logging.getLogger(__name__).warning("embedding on start failed; search stays on word match", exc_info=True)
        from prototype.api import degraded

        degraded.note("embedding", f"start_failed:{type(e).__name__}")  # audit P4: shown, not only one boot line
        return {"model": vectors.model_key(), "error": True}
