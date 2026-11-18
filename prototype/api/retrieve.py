"""Kind A retrieval over the five graphs (tech-1's kg-retrieval-plan S3), plus 1.1's R1 graph choice, L6, L7 and L8.

Signatures follow S3, so tech-1 can lift this module into `kb/src/kb/retrieve.py`. `graph` is required on every
function, with no default. A `cs` or `me` call sees its own graph plus `common`; `founder` and `design` see only
themselves. Every result carries a `graph` tag (the graph that owns the row) and a Source (R4, see sources.py).
"""

from __future__ import annotations

import json
import re
from functools import lru_cache

from prototype.api import db, sources
from prototype.api.config import ROOT

GRAPHS = ("common", "cs", "me", "founder", "design")
VISIBLE = {"common": ("common",), "cs": ("cs", "common"), "me": ("me", "common"),
           "founder": ("founder",), "design": ("design",)}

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


ENGINE_GOALS = {"GOAL_SDE": "goal_software_engineer", "GOAL_AI": "goal_ai_engineer", "GOAL_FOUNDER": "goal_founder",
                "GOAL_DESIGNER": "goal_designer"}  # the engine's goal ids -> the graph's goal nodes


@lru_cache(maxsize=64)
def goal_graph(goal_id: str) -> str | None:
    goal_id = ENGINE_GOALS.get(goal_id, goal_id)
    with db.cursor() as cur:
        cur.execute("SELECT graph FROM kg_nodes WHERE id = %s AND kind = 'goal'", (goal_id,))
        r = cur.fetchone()
    return r["graph"] if r else None


def programme_graph(programme: str | None) -> str:
    """Mechanical reads `me`; every other programme (CSE, AIDS, IDE ...) reads `cs`, which is where prototype 1 starts."""
    return "me" if programme and _ME.search(programme) else "cs"


def graphs_for(student) -> list[str]:
    """R1. The programme picks `cs` or `me`; each goal picks its own graph. Merged by rank by `merge`.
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
                  limit: int = 10, with_sources: bool = True) -> list[dict]:
    """Questions that test the skill or its `same_as` duplicates, by edge weight, then closeness to the wanted difficulty."""
    lo, hi = difficulty
    mid = (lo + hi) / 2
    with db.cursor() as cur:
        cur.execute(
            """SELECT q.id, q.format, q.question_text AS text, q.difficulty, q.source, nq.graph, max(m.w) AS w
               FROM kg_skill_material m
               JOIN kg_questions q ON q.id = m.item AND q.kind = 'question'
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


def _tsquery(text: str, mode: str) -> str:
    words = list(dict.fromkeys(w for w in _WORD.findall(text.lower()) if len(w) > 1))
    return (" | " if mode == "any" else " & ").join(words)


def find_skills(graph: str | list[str], text: str, limit: int = 5, config: str | None = None, mode: str | None = None) -> list[dict]:
    """Full-text lookup over skill names and aliases, ranked. `graph` may be a list (R1): rows merge by rank."""
    if isinstance(graph, (list, tuple)):
        return merge([find_skills(g, text, limit, config, mode) for g in graph], limit)
    config, mode = config or FTS_CONFIG, mode or FTS_MODE
    if config not in ("english", "simple"):
        raise ValueError(config)
    q = _tsquery(text or "", mode)
    if not q:
        return []
    with db.cursor() as cur:
        cur.execute(
            f"""WITH d AS (
                  SELECT k.id, k.name, n.graph,
                         setweight(to_tsvector('{config}', k.name), 'A')
                         || setweight(to_tsvector('{config}', coalesce(array_to_string(k.aliases, ' '), '')), 'B') AS v
                  FROM kg_skills k JOIN kg_nodes n ON n.id = k.id AND n.kind = 'skill' WHERE n.graph = ANY(%s)),
                q AS (SELECT to_tsquery('{config}', %s) AS q)
                SELECT d.id, d.name, d.graph, ts_rank_cd(d.v, q.q) AS rank FROM d, q WHERE d.v @@ q.q
                ORDER BY ts_rank_cd(d.v, q.q) DESC, d.id LIMIT %s""",
            (list(visible(graph)), q, limit),
        )
        return [{**dict(r), "rank": float(r["rank"])} for r in cur.fetchall()]


def find_skill(graph: str | list[str], text: str) -> str | None:
    """The one skill the words name: through `resolve`, so a topic's name gives that topic's best skill."""
    hit = resolve(graph, text, 1)
    return hit["skills"][0] if hit and hit["skills"] else None


# ---------------- Search over all three levels (tech-1, 17 Nov) ----------------
# One ranked list over L1 (course or Skill Map area), L2 (a topic directly under an L1) and L3 (a skill). Each row's own
# name is weight A, so the level whose name the words match comes first; its parent or children are weight C context:
#   L3: L3 name (A) · aliases (B) · its L2 names (C)
#   L2: L2 name (A) · its L3 names (C)
#   L1: L1 name (A) · its L2 names (C)
# The rank adds a name fit (how much of the row's own name the query covers), so a query that is a topic's name finds
# that topic before longer skill names that contain it ("NoSQL" -> the NoSQL topic, then "NoSQL stores: HBase, ...").
# Keyword only for now; the same text is what gets embedded if R7c goes ahead, and RRF then merges the two lists.
_NODE_ROWS = """
WITH RECURSIVE
l1 AS (SELECT n.id, coalesce(c.name, t.name) AS name, n.graph FROM kg_nodes n
         LEFT JOIN kg_courses c ON c.id = n.id LEFT JOIN kg_topics t ON t.id = n.id
       WHERE n.kind IN ('course', 'area') AND n.graph = ANY(%(g)s)),
l2 AS (SELECT DISTINCT t.id, t.name, n.graph, e.dst AS l1 FROM kg_topics t
         JOIN kg_nodes n ON n.id = t.id AND n.kind = 'topic' AND n.graph = ANY(%(g)s)
         JOIN kg_edges e ON e.src = t.id AND e.type = 'part_of' JOIN l1 ON l1.id = e.dst),
-- shortcut: data from before 4.1's ad05f34 can put a middle topic between a skill and its L2, so climb up to 4 hops;
-- once the three-level kg is synced here every skill is one hop from its L2
up (skill, node, d) AS (
  SELECT e.src, e.dst, 1 FROM kg_edges e JOIN kg_nodes s ON s.id = e.src AND s.kind = 'skill' AND s.graph = ANY(%(g)s)
  WHERE e.type = 'part_of'
  UNION ALL
  SELECT u.skill, e.dst, u.d + 1 FROM up u JOIN kg_edges e ON e.src = u.node AND e.type = 'part_of'
  WHERE u.d < 4 AND NOT EXISTS (SELECT 1 FROM l2 WHERE l2.id = u.node)),
sk AS (SELECT DISTINCT u.skill, l2.id AS l2, l2.name AS l2_name FROM up u JOIN l2 ON l2.id = u.node),
l3_ctx AS (SELECT skill, string_agg(DISTINCT l2_name, ' ') AS ctx FROM sk GROUP BY skill),
l2_ctx AS (SELECT sk.l2, string_agg(k.name, ' ') AS ctx FROM sk JOIN kg_skills k ON k.id = sk.skill GROUP BY sk.l2),
l1_ctx AS (SELECT l1, string_agg(DISTINCT name, ' ') AS ctx FROM l2 GROUP BY l1),
rows AS (
  SELECT k.id, 3 AS level, n.graph, k.name, k.name AS a, array_to_string(k.aliases, ' ') AS b, x.ctx AS c
  FROM kg_skills k JOIN kg_nodes n ON n.id = k.id AND n.kind = 'skill' LEFT JOIN l3_ctx x ON x.skill = k.id
  WHERE n.graph = ANY(%(g)s)
  UNION ALL
  SELECT t.id, 2, t.graph, t.name, t.name, NULL, x.ctx
  FROM (SELECT DISTINCT id, name, graph FROM l2) t LEFT JOIN l2_ctx x ON x.l2 = t.id
  UNION ALL
  SELECT l1.id, 1, l1.graph, l1.name, l1.name, NULL, x.ctx FROM l1 JOIN l1_ctx x ON x.l1 = l1.id),  -- with topics only:
  -- an external resource collection is a course with resources and no topics, so it isn't an L1
docs AS (SELECT id, level, graph, name, to_tsvector('{cfg}', name) AS nv,
                setweight(to_tsvector('{cfg}', a), 'A') || setweight(to_tsvector('{cfg}', coalesce(b, '')), 'B')
                || setweight(to_tsvector('{cfg}', coalesce({c}, '')), 'C') AS v FROM rows)
SELECT r.id, r.level, r.graph, r.name, {rank} AS rank FROM docs r, (SELECT to_tsquery('{cfg}', %(q)s) AS q) q
WHERE r.v @@ q.q ORDER BY rank DESC, r.level DESC, r.id LIMIT %(k)s"""
# rank + 2 x name fit: rank_fit2 in evals/sources/levels_eval.py, the best of the variants it compares
NODE_RANK = "ts_rank(r.v, q.q) + 2 * ts_rank(r.nv, q.q, 2)"


def find_nodes(graph: str | list[str], text: str, limit: int = 10, config: str | None = None,
               mode: str | None = None) -> list[dict]:
    """Full-text search over courses/areas (level 1), topics (2) and skills (3) in one ranked list. `graph` may be a
    list (R1): rows merge by rank. Each row: id, level, graph, name, rank."""
    if isinstance(graph, (list, tuple)):
        return merge([find_nodes(g, text, limit, config, mode) for g in graph], limit)
    config, mode = config or FTS_CONFIG, mode or FTS_MODE
    if config not in ("english", "simple"):
        raise ValueError(config)
    q = _tsquery(text or "", mode)
    if not q:
        return []
    with db.cursor() as cur:
        sql = _NODE_ROWS.format(cfg=config, rank=NODE_RANK, c="c")
        cur.execute(sql, {"g": list(visible(graph)), "q": q, "k": limit})
        return [{**dict(r), "rank": float(r["rank"])} for r in cur.fetchall()]


def skills_under(graph: str | list[str], node: str) -> list[str]:
    """The skills (L3) under a course, area or topic, in id order; a skill gives itself."""
    graphs = sorted({v for g in ([graph] if isinstance(graph, str) else graph) for v in visible(g)})
    # shortcut: id order, as Postgres holds no syllabus order (graph.json sorts its edges); add one if a course-level
    # question should start at the course's first topic
    with db.cursor() as cur:  # 4 hops: L1 > L2 > L3, plus pre-sync middle topics (see _NODE_ROWS)
        cur.execute("""WITH RECURSIVE down (id, d) AS (SELECT %s::text, 0 UNION
                         SELECT e.src, d.d + 1 FROM down d JOIN kg_edges e ON e.dst = d.id AND e.type = 'part_of'
                         WHERE d.d < 4)
                       SELECT DISTINCT n.id FROM down JOIN kg_nodes n ON n.id = down.id AND n.kind = 'skill'
                       WHERE n.graph = ANY(%s) ORDER BY n.id""", (node, graphs))
        return [r["id"] for r in cur.fetchall()]


def resolve(graph: str | list[str], text: str, limit: int = 20) -> dict | None:
    """What the student's words name, at any level, and the skills it stands for: {id, level, graph, name, rank,
    skills}. A skill stands for itself; a topic or course for the skills under it, the ones the words also match
    first, then the rest in id order. None when nothing matches."""
    hits = find_nodes(graph, text, 50)
    if not hits:
        return None
    top = hits[0]
    under = skills_under(graph, top["id"])
    inside = set(under)
    matched = [h["id"] for h in hits if h["level"] == 3 and h["id"] in inside]
    return {**top, "skills": list(dict.fromkeys(matched + under))[:limit]}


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
    p = ROOT / "experiments" / "prototype_1" / "data" / "real" / "course_alias.json"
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
    rows = merge([questions_for(g, s, limit=limit * 3) for g in graphs for s in skills])
    keep = [r for r in rows if r["source"] in ("pyq", "tutorial", "assignment")]
    return keep[:limit]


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
