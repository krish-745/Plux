"""Student-owned notebook blocks and their saved versions.

Notebook text never feeds proof, the plan or any model call (guarded by a test). If a later feature feeds notebook text to Plux, Forget everything must stop that use; it still never deletes the notes unless the student ticks Also delete my Notebook.
"""

from __future__ import annotations

import re
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from prototype.api import db

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_notebook_versions (
    id bigserial NOT NULL,
    student_id text NOT NULL,
    block_id uuid NOT NULL,
    version integer NOT NULL,
    kind text NOT NULL,
    source_id text,
    skill_id text,
    author text NOT NULL,
    content jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (student_id, block_id, version)
);
CREATE TABLE IF NOT EXISTS p1_notebook_mixes (
    student_id text NOT NULL,
    mix_id text NOT NULL,
    books jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (student_id, mix_id)
);
"""

router = APIRouter(prefix="/api/students/{sid}/notebook")

_COLUMNS = "block_id, version, kind, source_id, skill_id, author, content, created_at"


class BlockSave(BaseModel):
    block_id: UUID | None = None
    kind: Literal["text", "scene", "question", "citation", "own words"]
    source_id: str | None = None
    skill_id: str | None = None
    author: Literal["student", "plux", "verbatim"]
    content: dict[str, JsonValue]


class RestoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    to_version: int = Field(ge=1)


class MixRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    of: list[str] = Field(min_length=2, max_length=12, description="Course or goal ids, at least 2")


class NotesRequest(BaseModel):
    skill_ids: list[str] = Field(min_length=1, max_length=12)


class NotesDraft(BaseModel):
    status: Literal["proposed", "no_notes"]
    blocks: list[BlockSave]
    missing_skill_ids: list[str]


@router.post("/draft", response_model_exclude_none=True)
def draft(sid: str, request: NotesRequest) -> NotesDraft:
    """Build a cited Notebook proposal. Saving a block is a separate student action."""
    from prototype.api import source_material
    from prototype.api.engine import world

    return NotesDraft.model_validate(
        source_material.notes_draft(request.skill_ids, source_material.profile_graphs(world().profile(sid))),
    )


def _lock_student(cur, sid: str) -> None:
    # Serialize version allocation with other saves and with Forget Everything.
    cur.execute("SELECT pg_advisory_xact_lock(hashtextextended('p1_notebook_versions:' || %s, 0))", (sid,))


def save_scene_once(cur, sid: str, block_id: UUID, source_id: str, content: dict) -> None:
    """A code-authored scene (the studio report card) saved once, inside the caller's transaction."""
    _lock_student(cur, sid)
    cur.execute("""INSERT INTO p1_notebook_versions
                   (student_id, block_id, version, kind, source_id, author, content)
                   VALUES (%s, %s, 1, 'scene', %s, 'verbatim', %s) ON CONFLICT DO NOTHING""",
                (sid, block_id, source_id, Jsonb(content)))


@router.post("")
def save(sid: str, block: BlockSave) -> dict:
    with db.cursor() as cur, cur.connection.transaction():
        _lock_student(cur, sid)
        block_id = block.block_id
        version = 1
        if block_id is None:
            block_id = uuid4()
        else:
            cur.execute("SELECT version FROM p1_notebook_versions WHERE student_id=%s AND block_id=%s "
                        "ORDER BY version DESC LIMIT 1", (sid, block_id))
            latest = cur.fetchone()
            if latest is None:
                raise HTTPException(404, "no such notebook block")
            version = latest["version"] + 1
        cur.execute("INSERT INTO p1_notebook_versions "
                    "(student_id, block_id, version, kind, source_id, skill_id, author, content) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) "
                    f"RETURNING {_COLUMNS}",
                    (sid, block_id, version, block.kind, block.source_id, block.skill_id, block.author,
                     Jsonb(block.content)))
        return cur.fetchone()


@router.get("")
def blocks(sid: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute(f"""
            SELECT {_COLUMNS} FROM (
                SELECT DISTINCT ON (block_id) {_COLUMNS}, min(id) OVER (PARTITION BY block_id) AS first_id
                FROM p1_notebook_versions WHERE student_id=%s ORDER BY block_id, version DESC
            ) AS latest ORDER BY first_id
        """, (sid,))
        return cur.fetchall()


@router.get("/history")
def history(sid: str) -> list[dict]:
    """Every saved version of every block, oldest first: the Notebook's History list."""
    with db.cursor() as cur:
        cur.execute(f"SELECT {_COLUMNS} FROM p1_notebook_versions WHERE student_id=%s ORDER BY id", (sid,))
        return cur.fetchall()


@router.delete("/{block_id}")
def delete_block(sid: str, block_id: UUID) -> dict:
    """Take one block out of the student's own notebook (all its versions). Never touches proof or plans."""
    with db.cursor() as cur, cur.connection.transaction():
        _lock_student(cur, sid)
        cur.execute("DELETE FROM p1_notebook_versions WHERE student_id=%s AND block_id=%s", (sid, block_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "no such notebook block")
    return {"deleted": str(block_id)}


@router.get("/{block_id}/versions")
def versions(sid: str, block_id: UUID) -> list[dict]:
    with db.cursor() as cur:
        cur.execute(f"SELECT {_COLUMNS} FROM p1_notebook_versions WHERE student_id=%s AND block_id=%s "
                    "ORDER BY version", (sid, block_id))
        rows = cur.fetchall()
    if not rows:
        raise HTTPException(404, "no such notebook block")
    return rows


@router.post("/restore")
def restore(sid: str, request: RestoreRequest) -> dict:
    """Go back to the Notebook as it stood after its Nth saved version (History counts every version, oldest first).

    Append-only: a block edited since gets a new version copying its old content. A block first saved after that
    point is taken out, as the student's own Remove would. Nothing already saved is rewritten.
    """
    with db.cursor() as cur, cur.connection.transaction():
        _lock_student(cur, sid)
        cur.execute(f"SELECT id, {_COLUMNS} FROM p1_notebook_versions WHERE student_id=%s ORDER BY id", (sid,))
        rows = cur.fetchall()
        if request.to_version > len(rows):
            raise HTTPException(404, "no such notebook version")
        cutoff = rows[request.to_version - 1]["id"]
        latest: dict = {}
        then: dict = {}
        for row in rows:  # oldest first, so the last row of a block is its newest version
            latest[row["block_id"]] = row
            if row["id"] <= cutoff:
                then[row["block_id"]] = row
        restored, removed = [], []
        for block_id, now in latest.items():
            old = then.get(block_id)
            if old is None:
                cur.execute("DELETE FROM p1_notebook_versions WHERE student_id=%s AND block_id=%s", (sid, block_id))
                removed.append(str(block_id))
            elif old["version"] != now["version"]:
                content = {**old["content"], "what": f"Went back to version {request.to_version}"}
                cur.execute("INSERT INTO p1_notebook_versions "
                            "(student_id, block_id, version, kind, source_id, skill_id, author, content) "
                            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) "
                            f"RETURNING {_COLUMNS}",
                            (sid, block_id, now["version"] + 1, old["kind"], old["source_id"], old["skill_id"],
                             old["author"], Jsonb(content)))
                restored.append(cur.fetchone())
    return {"to_version": request.to_version, "restored": restored, "removed": removed}


_BOOK_ID = re.compile(r"[A-Za-z0-9_.-]{1,64}")


def _mix_out(row: dict) -> dict:
    # The server holds membership only. Title and syllabus order come from the course and goal data on the client.
    return {"id": row["mix_id"], "kind": "mix", "code": "Mix", "of": row["books"], "created_at": row["created_at"]}


@router.post("/mixes", status_code=201)
def make_mix(sid: str, request: MixRequest) -> dict:
    """A mix of 2+ courses or goals: a membership row only, blocks are never copied. The same set twice is a 409."""
    if len(set(request.of)) != len(request.of) or not all(_BOOK_ID.fullmatch(b) for b in request.of):
        raise HTTPException(422, "a mix needs 2 or more different course or goal ids")
    mix_id = "mix-" + "-".join(sorted(request.of))
    with db.cursor() as cur, cur.connection.transaction():
        _lock_student(cur, sid)
        cur.execute("INSERT INTO p1_notebook_mixes (student_id, mix_id, books) VALUES (%s,%s,%s) "
                    "ON CONFLICT DO NOTHING RETURNING mix_id, books, created_at", (sid, mix_id, Jsonb(request.of)))
        row = cur.fetchone()
    if row is None:
        raise HTTPException(409, "You already have that mix")
    return _mix_out(row)


@router.get("/mixes")
def mixes(sid: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT mix_id, books, created_at FROM p1_notebook_mixes WHERE student_id=%s ORDER BY created_at, mix_id",
                    (sid,))
        return [_mix_out(r) for r in cur.fetchall()]


@router.delete("/mixes/{mix_id}")
def delete_mix(sid: str, mix_id: str) -> dict:
    with db.cursor() as cur, cur.connection.transaction():
        _lock_student(cur, sid)
        cur.execute("DELETE FROM p1_notebook_mixes WHERE student_id=%s AND mix_id=%s", (sid, mix_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "no such mix")
    return {"deleted": mix_id}


@router.get("/search")
def search(sid: str, q: str = "", skill: str | None = None, book: str | None = None, source: str | None = None) -> dict:
    """Plain text match over the student's own latest blocks (text, scene title, the right answer, where it came from,
    the skill). `book` is a course, goal or mix id; a mix matches every block homed in any of its books."""
    q = q.strip()
    if len(q) < 2:
        return {"results": []}
    where, args = ["concat_ws(' ', content->>'text', content->>'title', content->>'right', content->>'from', skill_id) ILIKE %s"], []
    args.append("%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
    if skill:
        where.append("skill_id = %s")
        args.append(skill)
    if source:
        where.append("source_id = %s")
        args.append(source)
    with db.cursor() as cur:
        if book:
            cur.execute("SELECT books FROM p1_notebook_mixes WHERE student_id=%s AND mix_id=%s", (sid, book))
            mix = cur.fetchone()
            where.append("content->>'home' = ANY(%s)")
            args.append(mix["books"] if mix else [book])
        cur.execute(f"""
            SELECT {_COLUMNS} FROM (
                SELECT DISTINCT ON (block_id) {_COLUMNS}, min(id) OVER (PARTITION BY block_id) AS first_id
                FROM p1_notebook_versions WHERE student_id=%s ORDER BY block_id, version DESC
            ) AS latest WHERE {" AND ".join(where)} ORDER BY first_id LIMIT 50
        """, (sid, *args))
        found = cur.fetchall()
    results = []
    for r in found:
        c = r["content"] or {}
        text = next((c[k] for k in ("text", "title", "right") if isinstance(c.get(k), str) and c[k]), "")
        results.append({"block_id": r["block_id"], "version": r["version"], "kind": r["kind"], "skill_id": r["skill_id"],
                        "book": c.get("home"), "snippet": text if len(text) <= 160 else text[:159] + "…",
                        "source_id": r["source_id"]})
    return {"results": results}


def forget_all(cur, sid: str) -> None:
    """Delete every version within the caller's forget transaction."""
    _lock_student(cur, sid)
    cur.execute("DELETE FROM p1_notebook_versions WHERE student_id=%s", (sid,))
    cur.execute("DELETE FROM p1_notebook_mixes WHERE student_id=%s", (sid,))
