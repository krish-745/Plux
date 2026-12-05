"""Student-owned notebook blocks and their saved versions.

Notebook text never feeds proof, the plan or any model call (guarded by a test). If a later feature feeds notebook text to Plux, Forget everything must stop that use; it still never deletes the notes unless the student ticks Also delete my Notebook.
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, JsonValue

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


def forget_all(cur, sid: str) -> None:
    """Delete every version within the caller's forget transaction."""
    _lock_student(cur, sid)
    cur.execute("DELETE FROM p1_notebook_versions WHERE student_id=%s", (sid,))
