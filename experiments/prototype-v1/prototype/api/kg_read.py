"""Read the knowledge graph (tech-1's kg_* tables) for the prototype: items, courses, skills, notes, resources.

Week items from the engine wrap a question id: `quiz_<question id>__<topic>` or `ex_<question id>__<topic>`.
The payload for an unanswered item never carries the answer, the solution or the key.
"""

from __future__ import annotations

import re
from functools import lru_cache

from prototype.api import db
from prototype.api.grading import Key, answer_text, parse_key

def question_id(item_id: str) -> str:
    """`quiz_q_csx06_..._1__kruskal_mst` -> `q_csx06_..._1`. A bare question id passes through."""
    if "__" in item_id and item_id.startswith(("quiz_", "ex_")):
        return item_id.split("_", 1)[1].rsplit("__", 1)[0]
    return item_id


_ROWS: dict[str, dict] | None = None


def preload() -> int:
    """Every question with its stem and key, held in memory (3,700 rows): an item lookup never waits on the DB."""
    global _ROWS
    with db.cursor() as cur:
        cur.execute(
            """SELECT q.id, q.format, q.question_text, q.difficulty, q.source, s.question_text AS stem_text,
                      a.options, a.answer, a.solution
               FROM kg_questions q
               LEFT JOIN kg_questions s ON s.id = q.stem_id
               LEFT JOIN kg_answers a ON a.question_id = q.id"""
        )
        _ROWS = {r["id"]: dict(r) for r in cur.fetchall()}
    return len(_ROWS)


def _row(qid: str) -> dict | None:
    if _ROWS is None:
        preload()
    return _ROWS.get(qid)


def key_for(qid: str) -> tuple[Key, dict] | None:
    r = _row(qid)
    if r is None or r["answer"] is None:
        return None
    return parse_key(r["format"], r["answer"], r["options"]), r


def item_public(item_id: str) -> dict | None:
    """What the browser may see before answering."""
    qid = question_id(item_id)
    r = _row(qid)
    if r is None:
        return None
    k = key_for(qid)
    return {
        "item_id": item_id,
        "question_id": qid,
        "format": r["format"],
        "text": r["question_text"] or "",
        "stem": r["stem_text"],
        "options": r["options"] if r["format"] in ("mcq", "msq") else None,
        "difficulty": r["difficulty"],
        "source": r["source"],  # pyq | derived | tutorial | assignment
        "gradable": bool(k and k[0].gradable),
    }


def item_reveal(item_id: str) -> dict:
    """The answer and worked solution, for after the student has answered (or asked to be shown)."""
    qid = question_id(item_id)
    k = key_for(qid)
    if k is None:
        return {"answer": None, "solution": None}
    key, r = k
    return {"answer": answer_text(key, r["options"], r["answer"]), "solution": r["solution"]}


def solution_steps(item_id: str) -> list[str]:
    """The stored solution, split into steps, for the hint ladder's stored rungs."""
    sol = item_reveal(item_id).get("solution") or ""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+(?=[A-Z(])|\n+", sol) if p.strip()]
    return parts


@lru_cache(maxsize=1)
def course_names() -> dict[str, dict]:
    with db.cursor() as cur:
        cur.execute("SELECT id, name, course_code, credits, semester, course_type FROM kg_courses")
        return {r["course_code"] or r["id"]: dict(r) for r in cur.fetchall()}


@lru_cache(maxsize=4096)
def skill_name(skill_id: str) -> str:
    with db.cursor() as cur:
        cur.execute("SELECT name FROM kg_skills WHERE id = %s", (skill_id,))
        r = cur.fetchone()
    return r["name"] if r else skill_id.replace("_", " ")


def skill_notes(skill_id: str, limit: int = 2, max_chars: int = 1800) -> list[dict]:
    """Lecture notes that cover a skill (covers edges), strongest first. Notes may go into a prompt (decision E)."""
    with db.cursor() as cur:
        cur.execute(
            """SELECT n.id, n.name, left(n.note_text, %s) AS text, e.w
               FROM kg_edges e JOIN kg_notes n ON n.id = e.src
               WHERE e.type = 'covers' AND e.dst = %s AND n.note_text IS NOT NULL
               ORDER BY e.w DESC NULLS LAST, n.id LIMIT %s""",
            (max_chars, skill_id, limit),
        )
        return [dict(r) for r in cur.fetchall()]


def note_sources(note_ids: list[str]) -> list[dict]:
    """Where each note comes from: its file (sha256, as in kb's documents) and pages. For citations and the gold eval."""
    if not note_ids:
        return []
    with db.cursor() as cur:
        cur.execute(
            """SELECT n.id AS note_id, d.sha256, n.pages
               FROM kg_notes n JOIN documents d ON d.id = n.document_id WHERE n.id = ANY(%s)""",
            (list(note_ids),),
        )
        rows = {r["note_id"]: dict(r) for r in cur.fetchall()}
    return [{**rows[i], "pages": list(rows[i]["pages"] or [])} for i in note_ids if i in rows]


def skill_courses(skill_id: str) -> list[str]:
    """Course codes whose topic tree holds the skill (part_of, walked up with recursive SQL, D013)."""
    with db.cursor() as cur:
        cur.execute(
            """WITH RECURSIVE up(id) AS (
                 SELECT dst FROM kg_edges WHERE src = %s AND type = 'part_of'
                 UNION SELECT e.dst FROM kg_edges e JOIN up ON e.src = up.id WHERE e.type = 'part_of')
               SELECT DISTINCT coalesce(c.course_code, c.id) AS code FROM up JOIN kg_courses c ON c.id = up.id
               ORDER BY 1""",
            (skill_id,),
        )
        return [r["code"] for r in cur.fetchall()]


def find_skill(text: str) -> str | None:
    """The longest skill name (at least 5 letters) that appears in the text, from the whole graph."""
    if not text:
        return None
    with db.cursor() as cur:
        cur.execute(
            """SELECT id FROM kg_skills
               WHERE length(name) >= 5 AND position(lower(split_part(name, ':', 1)) IN lower(%s)) > 0
               ORDER BY length(split_part(name, ':', 1)) DESC LIMIT 1""",
            (text,),
        )
        r = cur.fetchone()
    return r["id"] if r else None
