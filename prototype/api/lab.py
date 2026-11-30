"""The tech lead's test lab (6.4): one page at /lab to chat as any student and see, for every turn, what the model
was sent, what it thought, what was retrieved, which tools ran, and where text was blocked or let through.

Read-only on the data: it only adds routes that read the call log (schema llm), the tool log and the graph's notes.
Dev use only; like the rest of /api/admin it has no login (the prototype has none).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse

from prototype.api import db

router = APIRouter()
PAGE = Path(__file__).with_name("lab.html")


@router.get("/lab", response_class=HTMLResponse, include_in_schema=False)
def lab_page() -> str:
    return PAGE.read_text(encoding="utf-8")


@router.get("/api/admin/lab/last-call")
def last_call() -> dict:
    """The newest call id, so the page can fetch exactly the calls one turn makes (id > this)."""
    with db.cursor() as cur:
        cur.execute("SELECT coalesce(max(id), 0) AS id FROM llm.llm_calls")
        return {"id": int(cur.fetchone()["id"])}


def _json(v: Any) -> Any:
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


@router.get("/api/admin/lab/calls")
def calls(after: int = Query(0, ge=0), student_id: str | None = None, limit: int = Query(30, le=200)) -> list[dict]:
    """Every model call after `after`: the full prompt sent (system and user/messages), the reply, the thinking,
    tokens, cost, latency and any error. Calls with no student (embeddings, probes) are included."""
    with db.cursor() as cur:
        cur.execute("""SELECT id, created_at, call_type, model, effort, system, "user", text, thinking, ok, error,
                              error_kind, latency_ms, input_tokens, output_tokens, reasoning_tokens, cost_usd, cached,
                              fake, attempts, student_id, turn_id, thread_id, sections, model_note
                       FROM llm.llm_calls WHERE id > %s AND (%s::text IS NULL OR student_id IS NULL OR student_id = %s)
                       ORDER BY id LIMIT %s""", (after, student_id, student_id, limit))
        rows = [dict(r) for r in cur.fetchall()]
    for r in rows:
        r["sections"] = _json(r["sections"])
        r["user"] = _json(r["user"])
    return rows


@router.get("/api/admin/lab/tools")
def tool_calls(turn_id: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT * FROM p1_tool_calls WHERE turn_id = %s ORDER BY id", (turn_id,))
        return [dict(r) for r in cur.fetchall()]


@router.get("/api/admin/lab/passages")
def passages(ids: str) -> list[dict]:
    """The text of retrieved notes or resources (the reply's cites), first 1,200 characters each."""
    want = [i for i in ids.split(",") if i][:20]
    with db.cursor() as cur:
        cur.execute("""SELECT n.id, n.kind, n.graph, coalesce(k.name, s.name, t.name, n.id) AS name,
                              left(k.note_text, 1200) AS text, s.course_id
                       FROM kg_nodes n LEFT JOIN kg_notes k ON k.id = n.id
                       LEFT JOIN kg_skills s ON s.id = n.id LEFT JOIN kg_topics t ON t.id = n.id
                       WHERE n.id = ANY(%s)""", (want,))
        rows = {r["id"]: dict(r) for r in cur.fetchall()}
    return [rows.get(i, {"id": i, "kind": "?", "text": None}) for i in want]


@router.get("/api/admin/lab/students")
def students() -> list[dict]:
    from prototype.api.engine import world

    w = world()
    out = []
    for s in w.student_ids:
        g = (w.raw.get(s) or {}).get("goal")
        out.append({"id": s, "goal": (g.get("statement") or g.get("type")) if isinstance(g, dict) else g})
    return out
