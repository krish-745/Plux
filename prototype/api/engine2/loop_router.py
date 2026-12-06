"""Routes for R-020 (rapid fire) and R-022 (fit band), mounted once in main.py:  app.include_router(loop_router.router)

GET  /api/engine2/{sid}/fit-band             -> the band, its words, the outside steps and the extra hours
POST /api/engine2/{sid}/rapid-fire/next      -> the next question, or {done: true, ...}
POST /api/engine2/{sid}/rapid-fire/answer    -> grades it, says what the card may show; on the last answer, records all
                                                the answers as `diagnostic_quiz` evidence and re-plans once

Answers live in p1_rapid_fire (created here, on first use); nothing is stored about a question beyond its id.
"""

from __future__ import annotations

import threading

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from experiments.prototype_1_3.orchestrator import PlanInvalid

from prototype.api import core_loop_runtime, db, grading, kg_read, onboarding
from prototype.api.engine import world
from prototype.api.engine2 import fit_band, rapid_fire as RF
from prototype.api.explain import topic_name

router = APIRouter(prefix="/api/engine2", tags=["engine2"])
_lock = threading.Lock()
_ready = False
SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_rapid_fire (
  student_id text NOT NULL, seq int NOT NULL, item_id text NOT NULL, micro text NOT NULL,
  correct boolean NOT NULL, dont_know boolean NOT NULL DEFAULT false, seconds double precision NOT NULL DEFAULT 0,
  PRIMARY KEY (student_id, seq)
);
CREATE TABLE IF NOT EXISTS p1_rapid_fire_done (student_id text PRIMARY KEY, version int, asked int NOT NULL);
"""


def _table() -> None:
    global _ready
    if not _ready:
        with db.cursor() as cur:
            cur.execute(SCHEMA)
        _ready = True


def _student(sid: str):
    w = world()
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return w, w.profile(sid)


@router.get("/{sid}/fit-band")
def get_fit_band(sid: str) -> dict:
    w, p = _student(sid)
    return fit_band.for_student(w, p)


def _stale_guard(w, sid: str) -> None:
    """/api/admin/reset rebuilds the engine store but not our tables: a done record from a newer plan than the store
    holds is stale, so its rows (and the done mark) go and the check starts over."""
    _table()
    with db.cursor() as cur:
        cur.execute("SELECT version FROM p1_rapid_fire_done WHERE student_id=%s", (sid,))
        done = cur.fetchone()
        if done and (done["version"] or 0) > w.latest(sid)[0]:
            cur.execute("DELETE FROM p1_rapid_fire WHERE student_id=%s", (sid,))
            cur.execute("DELETE FROM p1_rapid_fire_done WHERE student_id=%s", (sid,))


def _cands(w, p) -> list[RF.Cand]:
    goal = w.kg.goals.get(p.goal_id)
    if goal is None:
        return []
    ibm = onboarding.items_by_micro(w)
    claims = p.self_declared_skills or {}
    return [RF.Cand(micro=m, weight=float(goal.weights.get(m, 1.0)), items=ibm.get(m, []), claim=claims.get(m))
            for m in goal.targets if ibm.get(m)]


def _answers(sid: str, cands: list[RF.Cand]) -> tuple[list[RF.Answer], list[dict]]:
    _table()
    with db.cursor() as cur:
        cur.execute("SELECT item_id, micro, correct, dont_know, seconds FROM p1_rapid_fire "
                    "WHERE student_id=%s ORDER BY seq", (sid,))
        rows = cur.fetchall()
    idx = {i.item_id: i for c in cands for i in c.items}
    return [(idx[r["item_id"]], r["correct"], r["dont_know"]) for r in rows if r["item_id"] in idx], rows


def _cards(cands: list[RF.Cand], answers: list[RF.Answer]) -> list[dict]:
    """The claimed skills' cards after the check: untested or Beginner, never Intermediate (the proof rule's word)."""
    return [{"skill": c.micro, "name": topic_name(c.micro), "claimed": c.claim,
             "status": RF.card_status(c.claim, RF._on(answers, c.micro))} for c in cands if (c.claim or 0) > 0]


def _finish(w, sid: str, answers: list[RF.Answer], rows: list[dict]) -> dict:
    """Record every answer as diagnostic_quiz evidence and re-plan once. Idempotent per student."""
    _table()
    with db.cursor() as cur:
        cur.execute("SELECT version, asked FROM p1_rapid_fire_done WHERE student_id=%s", (sid,))
        done = cur.fetchone()
    if done:
        return {"version": done["version"], "tested_items": done["asked"], "replanned": False}
    with w.lock:
        now = w._at(sid)
        events = []
        for k, ((item, ok, _dk), r) in enumerate(zip(answers, rows)):
            res = w.kg.resources.get(item.item_id)
            ev = w._event(sid, item.micro, {"id": item.item_id, "minutes": float(res.minutes) if res else 5.0},
                          100.0 if ok else 0.0, 1, float(r["seconds"]) / 60.0, now + 0.01 * (k + 1))
            events.append(ev.model_copy(update={"signal_type": "diagnostic_quiz"}))
        version, replanned = w.latest(sid)[0], False
        if events:
            w.set_clock(sid, now + 0.01 * (len(events) + 1))
            try:
                out = w.buddy.process_events(events)
                version, replanned = out.get("version", version), bool(out.get("changed"))
            except PlanInvalid:
                pass  # the evidence is in the log; the plan stays as it was
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_rapid_fire_done (student_id, version, asked) VALUES (%s,%s,%s) "
                    "ON CONFLICT DO NOTHING", (sid, version, len(events)))
    return {"version": version, "tested_items": len(events), "replanned": replanned}


def _progress(answers) -> dict:
    return {"asked": len(answers), "min": RF.MIN_Q, "max": RF.MAX_Q}


@router.post("/{sid}/rapid-fire/next")
def rapid_next(sid: str) -> dict:
    w, p = _student(sid)
    with _lock:
        _stale_guard(w, sid)
        cands = _cands(w, p)
        answers, rows = _answers(sid, cands)
        d = RF.decide(cands, answers, sid)
        if d.done:
            return {"done": True, "reason": d.reason, "progress": _progress(answers), "cards": _cards(cands, answers),
                    "week_one": _finish(w, sid, answers, rows) if answers else None}
    pub = kg_read.item_public(d.item.item_id) or {}
    return {"done": False, "reason": d.reason, "topic": {"skill": d.item.micro, "name": topic_name(d.item.micro)},
            "progress": _progress(answers),
            "question": {k: pub.get(k) for k in ("item_id", "format", "text", "stem", "options", "sources")}}


class Answer(BaseModel):
    item_id: str
    response: int | list[int] | str | None = None
    dont_know: bool = False
    seconds: float = Field(0, ge=0, le=3600)


@router.post("/{sid}/rapid-fire/answer")
def rapid_answer(sid: str, body: Answer) -> dict:
    w, p = _student(sid)
    with _lock:
        _stale_guard(w, sid)
        cands = _cands(w, p)
        answers, rows = _answers(sid, cands)
        d = RF.decide(cands, answers, sid)
        if d.done or d.item.item_id != body.item_id:
            raise HTTPException(409, "that is not the question being asked; ask for the next one")
        k = kg_read.key_for(kg_read.question_id(body.item_id))
        if k is None or not k[0].gradable:
            raise HTTPException(500, "this question can not be graded")
        if not body.dont_know and body.response in (None, "", []):
            raise HTTPException(422, "pick an answer, or press Don't know")
        correct = False if body.dont_know else bool(grading.grade(k[0], body.response))
        with db.cursor() as cur:
            cur.execute("INSERT INTO p1_rapid_fire (student_id, seq, item_id, micro, correct, dont_know, seconds) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (sid, len(rows), body.item_id, d.item.micro, correct, body.dont_know, body.seconds))
        # the loop learns from every rapid-fire answer too (once: the key is this answer's place in the check)
        core_loop_runtime.bridge(w, sid, d.item.micro, kg_read.question_id(body.item_id), source="rapid_fire",
                                 key=str(len(rows)), correct=correct, seconds=body.seconds)
        answers = answers + [(d.item, correct, body.dont_know)]
        rows = rows + [{"seconds": body.seconds}]
        nxt = RF.decide(cands, answers, sid)
        out = {"correct": correct, "dont_know": body.dont_know, "progress": _progress(answers), "done": nxt.done,
               "cards": [c for c in _cards(cands, answers) if c["skill"] == d.item.micro]}
        if nxt.done:
            out["stop_reason"] = nxt.reason
            out["week_one"] = _finish(w, sid, answers, rows)
    reveal = kg_read.item_reveal(body.item_id)
    out.update(answer=reveal.get("answer"), sources=reveal.get("sources", []))
    return out
