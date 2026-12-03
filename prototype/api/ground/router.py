"""POST /api/ground and GET /api/ground/events (docs/architecture/v2-contracts-2026-12-01.md section 3.2).

For the admin eval lab and the retrieval evals only: the agent calls kb.ground.ground() in-process (04h section 4).
A slow or failed embedding falls back to word search. kb.ground waits for the embedding up to EMBED_TIMEOUT_MS
(2,500 ms by default).
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from prototype.api import retrieve as _wired  # noqa: F401  points kb at the prototype's cursor

router = APIRouter(prefix="/api/ground", tags=["ground"])


class GroundIn(BaseModel):
    text: str
    student_id: str | None = None  # accepted for the contract; the visible graphs come from `graph` until stream 6 passes them
    graph: str | list[str] = "cs"
    k: int = Field(5, ge=1, le=20)


@router.post("")
def post_ground(body: GroundIn) -> dict:
    from kb import ground as kb_ground
    r = kb_ground.ground(body.graph, body.text, k=body.k)
    out = r.model_dump()
    out["reason"] = out["fallback"]  # kb's own word: None, no_node, low_rank, no_vector
    out["fallback"] = "words_only" if r.fallback == "no_vector" else "none"
    return out


@router.get("/events")
def get_events(student_id: str | None = None, limit: int = Query(50, ge=1, le=500)) -> list[dict]:
    """Newest first. `student_id` is accepted and ignored because retrieval_events (04h section 5) has no student column."""
    from kb import db
    try:
        with db.cursor() as cur:
            cur.execute("SELECT id, turn_id, query_sha, graphs, reason, ms, at FROM retrieval_events ORDER BY id DESC LIMIT %s",
                        (limit,))
            rows = cur.fetchall()
    except Exception as e:  # noqa: BLE001  the table comes with migration 018
        raise HTTPException(404, "retrieval_events not available") from e
    return [{**r, "at": r["at"].isoformat() if r.get("at") else None} for r in rows]
