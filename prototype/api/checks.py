"""start_check: PRD v2 04c §3 tool 3, with 04e §7's question picker. Code picks the questions; Plux only offers them.

    start_check(w, sid, kind, card) -> {check_id, n_items, unit, kind} or {none: reason}

kind is placement, prove_it, review or test_out. A check is a session row with its questions chosen up front; nothing
is evidence until the student answers (GET /api/students/{sid}/checks/{id}, POST .../answers). Answers go through the
same engine path as a practice block (World.submit_block), so under P1_BELIEF=p2 prototype 2 scores them too.

The pick (04e §7): hard filters first, then the smallest |P - target|, ties broken by
sha256(student, unit, item, bank version). P = c + (1 - c) * sigmoid(a * (theta - b)).
- theta: prototype 2's ability under P1_BELIEF=p2; otherwise the engine's Elo ability (logit scale).
- a, b, c: prototype 2's item parameters (its calibrated difficulty when the nightly job has one; otherwise from the
  question's 1-10 rank), the same numbers prototype 2 scores the answer with.

Gaps, said plainly:
- the graph has no `needs_figure` column yet (04h's ALTER is not loaded), so that filter is a no-op until it is;
- there is no `machine-checked` trust tag on questions, so for kinds that can prove (prove_it, test_out, review)
  "trusted" means the server can grade it for certain (a stored key), the same rule the mock test uses;
- the Notebook does not exist in this app, so "not a Notebook-saved item" has nothing to filter.
No tools.py edit here: Claude-A registers TOOL and `run` at LLM v2 step 10.
"""

from __future__ import annotations

import hashlib
import math
import uuid

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from prototype.api import db, grading, kg_read, views

KINDS = ("placement", "prove_it", "review", "test_out")
N_ITEMS = {"placement": 3, "prove_it": 3, "review": 1, "test_out": 3}  # 03c LOOP-21: a 3-question test-out
PROVING = ("prove_it", "review", "test_out")  # kinds whose answers can make a topic Proven
SEEN_DAYS = 14
BANK_VERSION = "kg"  # the loaded bank; prototype 2's item version is added when it drives the engine

TOOL = {
    "name": "start_check",
    "description": "Start a short check on one topic: placement (where the student stands), prove_it (show it to "
                   "earn Proven), review (a due topic) or test_out (skip a topic the student says they know). Code "
                   "picks the questions; you only offer the check. Returns how many questions, or why there is none.",
    "parameters": {"type": "object", "additionalProperties": False, "required": ["kind", "card"],
                   "properties": {"kind": {"type": "string", "enum": list(KINDS)},
                                  "card": {"type": "string", "description": "the topic id"}}},
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_checks (
  id text PRIMARY KEY,
  student_id text NOT NULL,
  kind text NOT NULL,
  unit text NOT NULL,
  items jsonb NOT NULL,
  status text NOT NULL DEFAULT 'open',
  created_day double precision NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  answered jsonb
);
CREATE INDEX IF NOT EXISTS p1_checks_student ON p1_checks (student_id, created_at);
"""
_ready = False


def _ensure() -> None:
    global _ready
    if not _ready:
        with db.cursor() as cur:
            cur.execute(SCHEMA)
        _ready = True


# ---------------------------------------------------------------------------------------- the pick (04e §7)


def target(kind: str, c: float) -> float:
    if kind in ("placement", "test_out"):
        return (1.0 + c) / 2.0  # the most information
    if kind == "review":
        return 0.85
    return 0.75  # prove_it: practise-level, on questions not yet passed


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _ability(w, sid: str, unit: str) -> float:
    s = w.store.states(sid)[unit]
    if w.store._belief == "p2" and s.p2:
        return float(s.p2["theta"])
    return float(s.elo_theta)


def _params(qid: str, fmt: str | None, difficulty: float | None) -> tuple[float, float, float]:
    """(a, b, c) on prototype 2's scale, from its own rules: calibrated b when its job has one."""
    from experiments.prototype_2 import item_params
    from experiments.prototype_2.config import Config

    try:
        from prototype.api import mastery_p2

        b_ = mastery_p2._bridge
        if b_ is not None:
            ip = b_._item(qid)
            return ip.a, ip.b, ip.c
    except Exception:  # noqa: BLE001 - no Postgres for prototype 2: fall back to the rank
        pass
    cfg = Config()
    ip = item_params.item_params(qid, difficulty, fmt, None, cfg)
    return ip.a, ip.b, ip.c


def _seen(w, sid: str, days: float) -> set[str]:
    now = w.clock(sid)
    return {kg_read.question_id(e.item_id) for e in w.store.events(sid)
            if e.item_id and e.timestamp_days >= now - days}


def candidates(w, sid: str, unit: str) -> list[dict]:
    """The topic's assessed items, one per question, in the catalogue's order."""
    out, seen_q = [], set()
    for r in w.kg.resources_for(unit):
        if r.activity not in views.ASSESSED:
            continue
        qid = kg_read.question_id(r.id)
        if qid in seen_q or kg_read._row(qid) is None:
            continue
        seen_q.add(qid)
        out.append({"item_id": r.id, "question_id": qid, "format": r.format, "minutes": r.minutes})
    return out


def pick(w, sid: str, unit: str, kind: str, n: int | None = None) -> tuple[list[dict], str | None]:
    """Up to n questions for this check, or ([], reason). Never relaxes a filter (04e §7 Failure)."""
    n = n or N_ITEMS[kind]
    pool = candidates(w, sid, unit)
    if not pool:
        return [], "no_items"
    seen = _seen(w, sid, SEEN_DAYS)
    fresh = [c for c in pool if c["question_id"] not in seen]
    if kind == "review":  # not one of the unit's proof items
        proof = set(w.store.states(sid)[unit].passed_items)
        fresh = [c for c in fresh if c["item_id"] not in proof and c["question_id"] not in proof]
    if not fresh:
        return [], "all_seen"
    if kind in PROVING:
        fresh = [c for c in fresh if kg_read.key_for(c["question_id"]) is not None]
        if not fresh:
            return [], "all_untrusted"
    theta = _ability(w, sid, unit)
    ranked = []
    for c in fresh:
        row = kg_read._row(c["question_id"]) or {}
        a, b, g = _params(c["question_id"], row.get("format"), row.get("difficulty"))
        p = g + (1.0 - g) * _sigmoid(a * (theta - b))
        tie = hashlib.sha256(f"{sid}|{unit}|{c['item_id']}|{BANK_VERSION}".encode()).hexdigest()
        ranked.append((abs(p - target(kind, g)), tie, {**c, "p": round(p, 3)}))
    ranked.sort(key=lambda x: (x[0], x[1]))
    return [r[2] for r in ranked[:n]], None


# ---------------------------------------------------------------------------------------- the tool


def start_check(w, sid: str, kind: str, card: str) -> dict:
    if kind not in KINDS:
        return {"none": "unsupported", "why": f"kind must be one of {', '.join(KINDS)}"}
    unit = card
    if unit not in w.kg.micro:
        return {"none": "not_found", "why": f"{card} is not a topic in this student's graph"}
    if unit not in w.store.states(sid):
        return {"none": "not_found", "why": f"{card} is not one of this student's topics"}
    items, reason = pick(w, sid, unit, kind)
    if not items:
        return {"none": reason}
    _ensure()
    cid = "chk_" + uuid.uuid4().hex[:12]
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_checks (id, student_id, kind, unit, items, created_day) VALUES (%s,%s,%s,%s,%s,%s)",
                    (cid, sid, kind, unit, Jsonb(items), w.clock(sid)))
    return {"check_id": cid, "n_items": len(items), "unit": unit, "kind": kind}


def run(ctx, args: dict) -> dict:
    """The tool loop's entry (Claude-A wires it at step 10): ctx carries the World and the student id."""
    return start_check(ctx.w, ctx.sid, args.get("kind", ""), args.get("card", ""))


# ---------------------------------------------------------------------------------------- the routes

router = APIRouter()


def _load(sid: str, cid: str) -> dict:
    _ensure()
    with db.cursor() as cur:
        cur.execute("SELECT * FROM p1_checks WHERE id=%s AND student_id=%s", (cid, sid))
        row = cur.fetchone()
    if row is None:
        raise HTTPException(404, "no such check")
    return dict(row)


@router.get("/api/students/{sid}/checks/{cid}")
def get_check(sid: str, cid: str) -> dict:
    """The check's questions, without answers or solutions."""
    from prototype.api.explain import topic_name

    row = _load(sid, cid)
    qs = [{**(kg_read.item_public(it["item_id"]) or {}), "minutes": it["minutes"]} for it in row["items"]]
    return {"check_id": cid, "kind": row["kind"], "unit": row["unit"], "unit_name": topic_name(row["unit"]),
            "status": row["status"], "questions": qs}


class CheckAnswer(BaseModel):
    item_id: str
    response: int | list[int] | str | None = None
    seconds: float = Field(0, ge=0)


class CheckAnswers(BaseModel):
    answers: list[CheckAnswer] = Field(max_length=10)


@router.post("/api/students/{sid}/checks/{cid}/answers")
def answer_check(sid: str, cid: str, body: CheckAnswers) -> dict:
    """Graded on the server, then evidence through the same engine path as a block. A check is answered once."""
    from prototype.api.engine import world

    w = world()
    row = _load(sid, cid)
    if row["status"] != "open":
        raise HTTPException(409, "this check is already answered")
    items = {it["item_id"]: it for it in row["items"]}
    proven_before = views.proven_set(w, sid)
    graded, results = [], []
    for a in body.answers:
        it = items.get(a.item_id)
        if it is None:
            raise HTTPException(400, f"{a.item_id} isn't in this check")
        k = kg_read.key_for(it["question_id"])
        correct = None if k is None else grading.grade(k[0], a.response)
        results.append({"item_id": a.item_id, "correct": correct, **kg_read.item_reveal(a.item_id)})
        if correct is not None:
            graded.append({"item": {"id": a.item_id, "activity": "quiz_item", "minutes": it["minutes"]},
                           "correct": correct, "attempts": 1, "minutes": round(a.seconds / 60.0, 2)})
    out = w.submit_block(sid, row["unit"], graded) if graded else {"changed": False}
    with db.cursor() as cur:
        cur.execute("UPDATE p1_checks SET status='answered', answered=%s WHERE id=%s",
                    (Jsonb([{"item_id": r["item_id"], "correct": r["correct"]} for r in results]), cid))
    return {"check_id": cid, "results": results, "recorded": len(graded), "changed": out.get("changed", False),
            "proven_now": sorted(views.proven_set(w, sid) - proven_before)}
