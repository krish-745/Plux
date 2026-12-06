"""The notebook files what a student got wrong, and the lines a lesson saves, the way a student's own save does.

A missed check question (a plan block's answers, the Today deck) becomes one `question` block: the skill it checks,
its home book, the question, what the student answered and the right answer. A lesson's "save this line" is one `text`
block on the same path. Each source is filed once: a second miss of the same question, or a student pressing Save on
it afterwards, keeps the one block (the client's save path reads source ids the same way, base/notebookSave.ts).

The home book: a course the student is taking this semester that teaches the skill, else one they finished, else the
goal that needs it; None files it Loose. Notebook text stays context, never evidence (notebook.py).
"""

from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import APIRouter
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from prototype.api import db, grading, kg_read, notebook

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/students/{sid}/notebook")


def home_for(w, sid: str, skill: str | None) -> str | None:
    """The book a block on `skill` lives in: a registered course that teaches it, a finished one, else the goal."""
    if not skill:
        return None
    try:
        p = w.profile(sid)
    except (KeyError, ValueError):
        return None
    kg = w.kg
    for codes in (p.registered_courses, sorted(p.completed_courses)):
        teach = sorted((-kg.courses[c].teaches.get(skill, 0.0), c) for c in codes if c in kg.courses)
        if teach and teach[0][0] < 0:  # the course that covers the skill most deeply; the code breaks a tie
            return teach[0][1]
    for gid in [p.goal_id, *[g for g in p.goal_ids if g != p.goal_id]]:
        g = kg.goals.get(gid)
        if (g and skill in g.targets) or skill in kg.ext_goal_targets.get(gid, {}):
            return gid
    return None


def file_once(sid: str, *, source_id: str, skill_id: str | None, kind: str, content: dict) -> tuple[str, dict]:
    """Write one block unless this student already has one from `source_id`: ('saved', row) or ('already', row)."""
    with db.cursor() as cur, cur.connection.transaction():
        notebook._lock_student(cur, sid)
        cur.execute(f"SELECT {notebook._COLUMNS} FROM p1_notebook_versions WHERE student_id=%s AND source_id=%s "
                    "ORDER BY id DESC LIMIT 1", (sid, source_id))
        old = cur.fetchone()
        if old is not None:
            return "already", old
        cur.execute("INSERT INTO p1_notebook_versions (student_id, block_id, version, kind, source_id, skill_id, "
                    f"author, content) VALUES (%s, %s, 1, %s, %s, %s, 'verbatim', %s) RETURNING {notebook._COLUMNS}",
                    (sid, uuid4(), kind, source_id, skill_id, Jsonb(content)))
        return "saved", cur.fetchone()


def _yours(fmt: str, options: list | None, response) -> str:
    opts = options or []
    pick = lambda i: f"{grading.LETTERS[i]}. {opts[i]}" if isinstance(i, int) and 0 <= i < len(opts) else str(i)  # noqa: E731
    if fmt == "mcq" and isinstance(response, int):
        return pick(response)
    if fmt == "msq" and isinstance(response, list):
        return "; ".join(pick(i) for i in response)
    return "" if response is None else str(response)


def question_source(question_id: str) -> str:
    """The source id a saved question carries: the same one Today's Save button sends (riffs/today Play.tsx)."""
    return f"item-{question_id}"


def file_miss(w, sid: str, item_id: str, skill: str, response, where: str) -> str | None:
    """A wrong answer to a gradable question goes into the notebook. Returns 'saved', 'already' or None (no key).
    Never raises: a notebook write must not break grading."""
    try:
        qid = kg_read.question_id(item_id)
        k = kg_read.key_for(qid)
        if k is None:
            return None
        key, r = k
        options = r["options"] if r["format"] in ("mcq", "msq") and isinstance(r["options"], list) else None
        right = sorted(key.correct) if r["format"] == "mcq" and isinstance(key.correct, frozenset) else []
        content = {"kind": "question", "text": " ".join(x for x in (r["stem_text"], r["question_text"]) if x),
                   "from": where, "home": home_for(w, sid, skill),
                   "yours": _yours(r["format"], options, response),
                   "right": grading.answer_text(key, options, r["answer"]),
                   **({"options": options} if options else {}),
                   **({"answer": right[0]} if len(right) == 1 else {}),
                   **({"solution": r["solution"]} if r["solution"] else {})}
        state, _ = file_once(sid, source_id=question_source(qid), skill_id=skill, kind="question", content=content)
        return state
    except Exception:  # noqa: BLE001
        log.warning("notebook filing failed", exc_info=True)
        return None


class LineSave(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: str = Field(min_length=1, max_length=200)
    skill_id: str | None = Field(None, max_length=200)
    text: str = Field(min_length=1, max_length=4000)
    from_: str = Field("A lesson", alias="from", max_length=200)


@router.post("/line")
def save_line(sid: str, line: LineSave) -> dict:
    """A lesson's "save this line": one text block, word for word, filed under its skill and home book once."""
    from prototype.api.engine import world

    content = {"kind": "text", "text": line.text, "from": line.from_, "home": home_for(world(), sid, line.skill_id)}
    state, row = file_once(sid, source_id=line.source_id, skill_id=line.skill_id, kind="text", content=content)
    return {"state": state, "block": row}
