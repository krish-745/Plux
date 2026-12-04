"""Demo: what the agent did on each recent turn for one student. Read-only: plain SELECTs over p1_turns, p1_tool_calls
and llm.llm_calls (no prompts, no writes, no model calls). Everything goes through demo_board's key redaction."""
from __future__ import annotations

import json
import os

from fastapi import APIRouter, FastAPI, Query

from prototype.api import db


def _obj(v):
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def turns(student_id: str = Query(..., max_length=40), limit: int = Query(15, ge=1, le=50)) -> dict:
    from prototype.api.demo_board import SECRET_ENV, _redact

    with db.cursor() as cur:
        cur.execute("""SELECT p.id, p.client_turn_id, p.intent, p.source, p.text, p.reply, p.latency_ms, p.created_at,
                              (SELECT s.text FROM p1_turns s WHERE s.student_id = p.student_id AND s.role = 'student'
                                 AND s.client_turn_id IS NOT DISTINCT FROM p.client_turn_id AND s.id < p.id
                               ORDER BY s.id DESC LIMIT 1) AS asked
                       FROM p1_turns p WHERE p.student_id = %s AND p.role = 'professor' ORDER BY p.id DESC LIMIT %s""",
                    (student_id, limit))
        rows = [dict(r) for r in cur.fetchall()]
        keys = [r["client_turn_id"] for r in rows if r["client_turn_id"]]
        tools: dict = {}
        if keys:
            cur.execute("SELECT turn_id, name, args, ok, error, ms FROM p1_tool_calls "
                        "WHERE student_id = %s AND turn_id = ANY(%s) ORDER BY id", (student_id, keys))
            for r in cur.fetchall():
                tools.setdefault(r["turn_id"], []).append(dict(r))
    calls: dict = {}
    if keys:
        try:  # llm.llm_calls only exists once the model door has opened
            with db.cursor() as cur:
                cur.execute("""SELECT turn_id, call_type, model, ok, error, cached, fake, latency_ms, input_tokens,
                                      output_tokens, cost_usd FROM llm.llm_calls
                               WHERE student_id = %s AND turn_id = ANY(%s) ORDER BY id""", (student_id, keys))
                for r in cur.fetchall():
                    calls.setdefault(r["turn_id"], []).append({**dict(r), "cost_usd": float(r["cost_usd"] or 0)})
        except Exception:  # noqa: BLE001
            calls.clear()
    out = []
    for r in rows:
        rep = _obj(r["reply"]) or {}
        rep = rep if isinstance(rep, dict) else {}
        det = rep.get("detail") or {}
        k = r["client_turn_id"]
        out.append({"id": r["id"], "turn_id": k, "at": r["created_at"].isoformat(), "asked": r["asked"],
                    "reply": r["text"], "intent": r["intent"], "source": r["source"], "ms": r["latency_ms"],
                    "cites": rep.get("cites") or [], "sources": rep.get("sources") or [],
                    "blocked": det.get("blocked") or det.get("rejected") or [],
                    "claim_check": det.get("claim_check"), "fallback": det.get("fallback"),
                    "tools": tools.get(k, []), "model_calls": calls.get(k, [])})
    secrets = [v for key, v in os.environ.items() if SECRET_ENV.search(key) and v and len(v) >= 8]
    return _redact({"student_id": student_id, "turns": out}, secrets)


def mount(app: FastAPI) -> None:
    router = APIRouter(prefix="/demo/agent-view", tags=["demo"])
    router.get("/turns")(turns)
    app.include_router(router)
