"""Read the knowledge graph (tech-1's kg_* tables) for the prototype: items, courses, skills, notes, resources.

Week items from the engine wrap a question id: `quiz_<question id>__<topic>` or `ex_<question id>__<topic>`.
The payload for an unanswered item never carries the answer, the solution or the key.
"""

from __future__ import annotations

import re
from functools import lru_cache

from kg.teaching_links import links_for_item
from prototype.api import db, qgen_bank, sources
from prototype.api.grading import Key, answer_text, parse_key

def question_id(item_id: str) -> str:
    """`quiz_q_csx06_..._1__kruskal_mst` -> `q_csx06_..._1`. A bare question id passes through."""
    if "__" in item_id and item_id.startswith(("quiz_", "ex_")):
        return item_id.split("_", 1)[1].rsplit("__", 1)[0]
    return item_id


_ROWS: dict[str, dict] | None = None


def preload() -> int:
    """Cache displayable questions with their stems and keys for student item lookups."""
    global _ROWS
    with db.cursor() as cur:
        cur.execute(
            """SELECT q.id, q.format, q.question_text, q.difficulty, q.source, n.graph, s.question_text AS stem_text,
                      a.options, a.answer, a.solution, h.nudge, h.step
               FROM kg_questions q JOIN kg_nodes n ON n.id = q.id
               LEFT JOIN kg_hints h ON h.question_id = q.id
               LEFT JOIN kg_questions s ON s.id = q.stem_id
               LEFT JOIN kg_answers a ON a.question_id = q.id
               WHERE NOT q.needs_figure"""
        )
        _ROWS = {r["id"]: dict(r) for r in cur.fetchall()}
        # GENERATE_QUESTION=on adds judge-verified generated items to the same store; off (default) adds nothing
        _ROWS.update({g["id"]: qgen_bank.kg_row(g) for g in qgen_bank.fetch(cur)})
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


# Onboarding asks short questions: a long passage in the first minutes loses the student. 300 characters of question,
# shared passage and options together covers about two thirds of the bank; longer questions stay for practice.
SHORT_CHARS = 300


def question_chars(item_id: str) -> int:
    """How much the student reads for one question: its text, its shared passage (stem) and its options."""
    r = _row(question_id(item_id))
    if r is None:
        return 10**9
    options = r["options"] or []
    return (len(r["question_text"] or "") + len(r["stem_text"] or "")
            + sum(len(str(o)) for o in (options if isinstance(options, list) else [options])))


def prefer_short(items: list, key=lambda item: item.item_id, need: int = 1) -> list:
    """The short questions when there are at least `need` of them; otherwise all, so a subject is never left unasked."""
    short = [item for item in items if question_chars(key(item)) <= SHORT_CHARS]
    return short if len(short) >= need else list(items)


@lru_cache(maxsize=8192)
def _sources(qid: str) -> tuple:
    r = _row(qid)
    if r is not None and r.get("generated"):
        return (qgen_bank.source(r),)
    return (sources.source_of(qid),)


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
        "sources": list(_sources(qid)),  # R4: where the question came from (never the answer)
    }


def teaching_sources(item_id: str) -> list[dict] | None:
    """Public citation metadata for an item already visible to the student."""
    qid = question_id(item_id)
    row = _row(qid)
    if row is None:
        return None
    fields = ("source_id", "title", "provenance", "confidence", "page", "url", "licence")
    return [{field: link[field] for field in fields} for link in links_for_item(row.get("graph"), qid)]


def item_reveal(item_id: str) -> dict:
    """The answer and worked solution, for after the student has answered (or asked to be shown)."""
    qid = question_id(item_id)
    k = key_for(qid)
    if k is None:
        return {"answer": None, "solution": None, "sources": list(_sources(qid))}
    key, r = k
    return {"answer": answer_text(key, r["options"], r["answer"]), "solution": r["solution"],
            "sources": list(_sources(qid))}


def stored_hint(item_id: str, rung: int) -> str | None:
    """The pre-made hint for rung 1 (nudge) or 2 (worked step), from kg_hints (R-034); None when there is none."""
    r = _row(question_id(item_id)) or {}
    return r.get({1: "nudge", 2: "step"}.get(rung, ""))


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


# skill_notes, skill_courses and find_skill moved to retrieve.py (R3, L7): they take a graph now.
