"""T254: what the Plux agent did on each turn for one student, from the logs only (no model calls).
Per professor turn: the reply record (cites, memory used, checks), the tool calls with args and results
(p1_tool_calls) and the model calls (llm.llm_calls) that share the turn's client_turn_id. Full prompts load on demand."""
from __future__ import annotations

import json
import re
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from prototype.api import db

router = APIRouter(tags=["admin console"])  # mounted under /api/admin by admin.router

_SECRET = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|Bearer\s+[A-Za-z0-9._\-]{8,}|(?i:api[_-]?key|secret|token|password)[\"']?\s*[:=]\s*[\"']?[^\s\"',}]{4,})")
_ENVKEY = re.compile(r"(?i)^(.*[_-])?(api[_-]?key|secret|token|password|authorization)$")


def _clean(v: Any) -> Any:
    """Never show keys or environment values: drop secret-looking keys, mask secret-looking strings."""
    if isinstance(v, dict):
        return {k: ("[hidden]" if _ENVKEY.search(str(k)) and not isinstance(x, (dict, list)) else _clean(x))
                for k, x in v.items()}
    if isinstance(v, list):
        return [_clean(x) for x in v]
    if isinstance(v, str):
        return _SECRET.sub("[hidden]", v)
    return v


def _json(v: Any) -> Any:
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


@router.get("/students/{sid}/turns")
def turns(sid: str, limit: int = Query(20, ge=1, le=100), before: int | None = None) -> dict:
    """Newest first. `before` is a p1_turns id, for the next page."""
    with db.cursor() as cur:
        cur.execute("""SELECT p.id, p.client_turn_id, p.thread_id, p.intent, p.source, p.text, p.reply, p.latency_ms,
                              p.created_at, (SELECT s.text FROM p1_turns s WHERE s.student_id = p.student_id
                                 AND s.thread_id IS NOT DISTINCT FROM p.thread_id
                                 AND s.client_turn_id IS NOT DISTINCT FROM p.client_turn_id AND s.role = 'student'
                                 LIMIT 1) AS asked
                       FROM p1_turns p WHERE p.student_id = %s AND p.role = 'professor'
                         AND (%s::bigint IS NULL OR p.id < %s) ORDER BY p.id DESC LIMIT %s""", (sid, before, before, limit))
        rows = [dict(r) for r in cur.fetchall()]
        keys = [r["client_turn_id"] for r in rows if r["client_turn_id"]]
        tools: dict[str, list] = {}
        calls: dict[str, list] = {}
        if keys:
            cur.execute("SELECT turn_id, name, args, result, ok, error, ms FROM p1_tool_calls "
                        "WHERE student_id = %s AND turn_id = ANY(%s) ORDER BY id", (sid, keys))
            for r in cur.fetchall():
                tools.setdefault(r["turn_id"], []).append(_clean(dict(r)))
    if keys:
        try:  # llm.llm_calls exists once the model door has opened (a key is set); until then there are no calls
            with db.cursor() as cur:
                cur.execute("""SELECT id, turn_id, call_type, model, ok, error, cached, fake, latency_ms, input_tokens,
                                      output_tokens, reasoning_tokens, cost_usd FROM llm.llm_calls
                               WHERE student_id = %s AND turn_id = ANY(%s) ORDER BY id""", (sid, keys))
                for r in cur.fetchall():
                    calls.setdefault(r["turn_id"], []).append({**dict(r), "cost_usd": float(r["cost_usd"] or 0)})
        except Exception:  # noqa: BLE001
            calls.clear()
    out = []
    for r in rows:
        k = r["client_turn_id"]
        rep = _json(r["reply"]) or {}
        det = rep.get("detail") or {}
        mc = calls.get(k, [])
        out.append({"id": r["id"], "turn_id": k, "at": r["created_at"].isoformat(), "asked": r["asked"],
                    "answer": r["text"], "intent": r["intent"], "source": r["source"], "latency_ms": r["latency_ms"],
                    "cites": rep.get("cites") or [], "sources": _clean(rep.get("sources") or []),
                    "memory_used": _clean(rep.get("used_memories") or []),
                    "checks": _clean({x: det.get(x) for x in ("leak_blocked", "blocked", "rejected", "claim_check",
                                                              "fallback") if x in det}),
                    "tool_calls": tools.get(k, []), "model_calls": mc,
                    "totals": {"calls": len(mc), "ms": sum(c["latency_ms"] or 0 for c in mc),
                               "usd": round(sum(c["cost_usd"] for c in mc), 6),
                               "input_tokens": sum(c["input_tokens"] or 0 for c in mc),
                               "output_tokens": sum(c["output_tokens"] or 0 for c in mc)}})
    return {"student_id": sid, "turns": out, "next_before": rows[-1]["id"] if len(rows) == limit else None}


@router.get("/students/{sid}/turns/{turn_id}/calls/{call_id}")
def call_prompt(sid: str, turn_id: str, call_id: int) -> dict:
    """One model call in full: system, messages and answer, as logged."""
    with db.cursor() as cur:
        cur.execute("""SELECT id, call_type, model, system, "user", text, thinking, sections, error, created_at
                       FROM llm.llm_calls WHERE id = %s AND student_id = %s AND turn_id = %s""", (call_id, sid, turn_id))
        r = cur.fetchone()
    if not r:
        raise HTTPException(404, "No such call for this turn.")
    r = dict(r)
    r["created_at"] = str(r["created_at"])  # text in the call log
    for k in ("user", "sections"):
        r[k] = _json(r[k])
    return _clean(r)
