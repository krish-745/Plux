"""S6: flagging a question.

A GENERATED question (source "derived": the key was written by a model and no person has checked it) that a
student flags is held out of that student's evidence, right or wrong, until an admin clears the flag. A flag on a
past-paper or other person-written question only goes to the review list and holds nothing.

State is an append-only log, p1_flag_events: `flag` and `clear` rows. The held set is read from the latest row
per student and question, so replaying the evidence log and this log gives the same state every time (Part 4,
rule 1). The engine side is P1Store.replay in engine.py, which skips held answers and adds one guard: a topic with
an open hold is Proven only if it is Proven both with and without the held answers, so flagging a miss can't
earn proof.

On flag or clear the student's beliefs are rebuilt. The plan isn't re-made at once; the next answer re-plans on the
rebuilt beliefs (no new version here, so no version without a trigger).
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from prototype.api import db, kg_read

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_flag_events (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  question_id text NOT NULL,
  kind text NOT NULL,             -- flag | clear
  generated boolean NOT NULL,     -- a model-written key: the flag holds the question out of her evidence
  reason text,
  note text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_flag_events_sq ON p1_flag_events (student_id, question_id, id);
"""

COPY = {
    "held": "Thanks. This one won't count, right or wrong, until we've looked.",
    "listed": "Thanks. It's on the review list.",
    "held_badge": "Not counted for now",
    "held_note": "You flagged this one, so it isn't counted yet.",
}

router = APIRouter()


def is_generated(question_id: str) -> bool:
    pub = kg_read.item_public(question_id)
    return bool(pub and pub["source"] == "derived")


def held_questions(sid: str) -> set[str]:
    """Question ids whose latest event for this student is a flag on a generated question."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT question_id FROM (SELECT DISTINCT ON (question_id) question_id, kind, generated "
            "FROM p1_flag_events WHERE student_id=%s ORDER BY question_id, id DESC) t "
            "WHERE kind='flag' AND generated", (sid,))
        return {r["question_id"] for r in cur.fetchall()}


def _rebuild(sid: str) -> None:
    from prototype.api.engine import world

    w = world()
    with w.lock:
        w.store.replay(sid)


def flag(sid: str | None, question_id: str, reason: str, note: str | None) -> dict:
    """Record a flag. Always goes on the review list; holds the answer out only for a generated question."""
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_flags (student_id, question_id, reason, note) VALUES (%s,%s,%s,%s)",
                    (sid, question_id, reason[:40], (note or "")[:500]))
    from prototype.api.engine import world

    gen = is_generated(question_id)
    known = bool(sid) and sid in world().student_ids
    held = gen and known
    if known:
        if question_id not in held_questions(sid):
            with db.cursor() as cur:
                cur.execute("INSERT INTO p1_flag_events (student_id, question_id, kind, generated, reason, note) "
                            "VALUES (%s,%s,'flag',%s,%s,%s)", (sid, question_id, gen, reason[:40], (note or "")[:500]))
            if held:
                _rebuild(sid)
    return {"ok": True, "held": held, "message": COPY["held"] if held else COPY["listed"]}


def clear(question_id: str) -> list[str]:
    """Admin clears the flag: the answers count again. One `clear` row per student who had it open."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT student_id FROM (SELECT DISTINCT ON (student_id) student_id, kind, generated FROM p1_flag_events "
            "WHERE question_id=%s ORDER BY student_id, id DESC) t WHERE kind='flag'", (question_id,))
        sids = [r["student_id"] for r in cur.fetchall()]
        for s in sids:
            cur.execute("INSERT INTO p1_flag_events (student_id, question_id, kind, generated) "
                        "VALUES (%s, %s, 'clear', %s)", (s, question_id, is_generated(question_id)))
    for s in sids:
        _rebuild(s)
    return sids


class Flag(BaseModel):
    student_id: str | None = None
    reason: str
    note: str | None = None


@router.post("/api/items/{item_id}/flag")
def flag_route(item_id: str, body: Flag) -> dict:
    if kg_read.item_public(item_id) is None:
        raise HTTPException(404, "no such question")
    return flag(body.student_id, kg_read.question_id(item_id), body.reason, body.note)


@router.get("/api/admin/flags")
def review_list() -> dict:
    """Every flagged question, with who flagged it and its state: held (generated, open), cleared, or review only."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT DISTINCT ON (student_id, question_id) student_id, question_id, kind, generated, reason, note, "
            "created_at FROM p1_flag_events ORDER BY student_id, question_id, id DESC")
        rows = [dict(r) for r in cur.fetchall()]
    for r in rows:
        r["status"] = "cleared" if r["kind"] == "clear" else ("held" if r["generated"] else "review_only")
    rows.sort(key=lambda r: r["created_at"], reverse=True)
    return {"flags": rows, "held": sum(1 for r in rows if r["status"] == "held")}


@router.post("/api/admin/flags/{question_id}/clear")
def clear_route(question_id: str) -> dict:
    return {"ok": True, "cleared_for": clear(question_id)}
