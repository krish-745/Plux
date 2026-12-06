"""Live journey: run simulated weeks on the REAL student, so the student's own screens move forward (asked for by the
product lead, 17 Nov: "the admin's fast-forward is not visible in the real profile").

The console's other simulators (fast-forward, twins, the time machine) still run on throwaway copies. This one is
different on purpose: it writes answers to the student's own record, moves their clock and re-plans, exactly as if
the student had studied. Every run is a batch that can be undone (the answers, plan versions and clock it added are
removed and the beliefs replayed), and `up.sh reset` still restores the seed.

Each simulated week is realistic rather than all-or-nothing: some blocks are skipped (missed), some items inside a
block are skipped (partial), wrong answers are failed checks. The week's plan as it stood when the week began, with
each item's outcome, is kept in p1_week_log, which the student's Plan tab shows as "past weeks".
"""

from __future__ import annotations

import json
import math
import random

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from prototype.api import db, reasons
from prototype.api.engine import ACTIVITY_SIGNAL, DAYS_PER_WEEK, World, world
from prototype.api.views import ASSESSED, topic_name

router = APIRouter(prefix="/api/admin/live", tags=["admin"])

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_sim_batches (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  pattern text NOT NULL,
  weeks int NOT NULL,
  before_event_id bigint NOT NULL,
  after_event_id bigint,
  before_version int NOT NULL,
  before_clock double precision NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE p1_sim_batches ADD COLUMN IF NOT EXISTS after_event_id bigint;
CREATE TABLE IF NOT EXISTS p1_week_log (
  id bigserial PRIMARY KEY,
  batch_id bigint NOT NULL,
  student_id text NOT NULL,
  week_no int NOT NULL,
  start_day double precision NOT NULL,
  quality text NOT NULL,
  version_from int NOT NULL,
  version_to int NOT NULL,
  blocks jsonb NOT NULL,
  summary jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS p1_week_log_student ON p1_week_log (student_id, start_day);
"""

# How each kind of week behaves: chance a whole block is skipped, chance one item is skipped, chance an answer is right.
PROFILES = {
# "strong" is a student who studies well (95% right, on time). At the copy simulators' 90% the engine's ability
# estimate settles near 0.82, under its 0.85 proof bar (D017), so nothing is ever proven; 95% lets topics prove.
    "strong": {"skip_block": 0.05, "skip_item": 0.05, "p_right": 0.95, "pace": (0.6, 1.0)},
    "mixed": {"skip_block": 0.15, "skip_item": 0.15, "p_right": 0.6, "pace": (0.8, 1.3)},
    "weak": {"skip_block": 0.35, "skip_item": 0.25, "p_right": 0.3, "pace": (1.0, 1.6)},
    "top": {"skip_block": 0.0, "skip_item": 0.0, "p_right": 1.0, "pace": (0.6, 0.9)},
}
# A pattern is the quality of each week in turn (repeated if the run is longer).
PATTERNS = {
    "strong": ["strong"],
    "mixed": ["mixed"],
    "weak": ["weak"],
    "top": ["top"],
    "varied": ["top", "mixed", "weak", "strong", "top", "weak"],
    "slipping": ["top", "strong", "mixed", "weak", "weak", "weak"],
    "recovering": ["weak", "weak", "mixed", "strong", "top", "top"],
}
_READY = False


def _ensure() -> None:
    global _READY
    if not _READY:
        with db.cursor() as cur:
            cur.execute(SCHEMA)
        _READY = True


def _known(sid: str) -> World:
    from prototype.api import admin

    w = admin._w()
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    if "~" in sid:
        raise HTTPException(400, "that is a throwaway copy, not a student")
    return w


def _block_status(items: list[dict]) -> str:
    st = [i["status"] for i in items if i["assessed"]] or [i["status"] for i in items]
    if all(s == "missed" for s in st):
        return "missed"
    if all(s == "done" for s in st):
        return "done"
    tried = [s for s in st if s != "missed"]
    if tried and sum(s == "failed" for s in tried) * 2 >= len(tried):
        return "failed"
    return "partial"


def _one_week(w: World, sid: str, quality: str, seed: str) -> dict:
    """One week on the real student. The items come from the plan as it stood on day one of the week."""
    prof = PROFILES[quality]
    rng = random.Random(seed)
    start = w.clock(sid)
    v0, plan = w.latest(sid)
    blocks, _ = w.calendar_blocks(sid, w.week_of(sid, plan))
    from prototype.api import calendar_student
    calendar_week = calendar_student.week(w, sid, at_clock=start, aligned=False)
    targets = calendar_student.day_budgets(calendar_week, int(w.profile(sid).weekly_hours_available * 60))
    available = [index for index, target in enumerate(targets)
                 if target["minutes"] > 0 and not (
                     calendar_week["days"][index].get("holiday")
                     and not calendar_week["study_holidays"])]
    n = max(1, len(blocks))
    logged, triggers = [], set()
    for k, b in enumerate(blocks):
        skip_block = not available or rng.random() < prof["skip_block"]
        items, graded = [], []
        for it in b["items"]:
            assessed = it["activity"] in ASSESSED
            if skip_block or rng.random() < prof["skip_item"]:
                status = "missed"
            elif assessed and it["activity"] in ACTIVITY_SIGNAL:
                ok = rng.random() < prof["p_right"]
                status = "done" if ok else "failed"
                graded.append({"item": it, "correct": ok, "attempts": 1 if ok else rng.choice((1, 2)),
                               "minutes": float(it["minutes"]) * rng.uniform(*prof["pace"])})
            else:
                status = "done"  # a reading or a video: done means opened, it is never evidence
            items.append({"id": it["id"], "activity": it["activity"], "minutes": it["minutes"],
                          "assessed": assessed, "status": status})
        if graded:
            offset = available[min(len(available) - 1, k * len(available) // n)]
            w.set_clock(sid, max(w.clock(sid), math.floor(start) + offset + 0.5))
            out = w.submit_block(sid, b["micro"], graded, source="livesim")
            triggers |= {t for t in out.get("triggers", []) if t not in ("NO_TRIGGER", "NO_EVIDENCE")}
        logged.append({"topic": b["micro"], "name": topic_name(b["micro"]), "reason": b.get("reason"),
                       "minutes": round(sum(i["minutes"] for i in b["items"])), "items": items,
                       "status": _block_status(items)})
    w.set_clock(sid, start + DAYS_PER_WEEK)
    v1 = w.latest(sid)[0]
    count = {s: sum(1 for b in logged for i in b["items"] if i["status"] == s) for s in ("done", "failed", "missed")}
    bcount = {s: sum(1 for b in logged if b["status"] == s) for s in ("done", "partial", "failed", "missed")}
    return {"start_day": start, "quality": quality, "version_from": v0, "version_to": v1, "blocks": logged,
            "summary": {"items": count, "blocks": bcount, "triggers": sorted(triggers),
                        "why": [reasons.sentence(t) for t in sorted(triggers)]}}


class LiveIn(BaseModel):
    weeks: int = Field(4, ge=1, le=8)
    pattern: str = Field("varied", pattern="^(" + "|".join(PATTERNS) + ")$")


@router.post("/{sid}")
def run(sid: str, body: LiveIn | None = None) -> dict:
    """Run `weeks` simulated weeks on the real student. Returns each week's outcome and the batch id to undo."""
    body = body or LiveIn()
    _ensure()
    w = _known(sid)
    seq = PATTERNS[body.pattern]
    with w.lock:
        before_ev = max((e.event_id for e in w.store.events(sid)), default=0)
        before_v, before_c = w.latest(sid)[0], w.clock(sid)
        with db.cursor() as cur:
            cur.execute("INSERT INTO p1_sim_batches (student_id, pattern, weeks, before_event_id, before_version, "
                        "before_clock) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                        (sid, body.pattern, body.weeks, before_ev, before_v, before_c))
            bid = cur.fetchone()["id"]
        with db.cursor() as cur:
            cur.execute("SELECT COALESCE(MAX(week_no), 0) AS n FROM p1_week_log WHERE student_id=%s", (sid,))
            wk0 = cur.fetchone()["n"]
        weeks = []
        for i in range(body.weeks):
            q = seq[i % len(seq)]
            res = _one_week(w, sid, q, f"{sid}-{bid}-{i}-{q}")
            with db.cursor() as cur:
                cur.execute("INSERT INTO p1_week_log (batch_id, student_id, week_no, start_day, quality, version_from, "
                            "version_to, blocks, summary) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                            (bid, sid, wk0 + i + 1, res["start_day"], q, res["version_from"], res["version_to"],
                             json.dumps(res["blocks"]), json.dumps(res["summary"])))
            weeks.append({"week": wk0 + i + 1, **{k: res[k] for k in ("quality", "version_from", "version_to", "summary")}})
        after_ev = max((e.event_id for e in w.store.events(sid)), default=0)
        with db.cursor() as cur:
            cur.execute("UPDATE p1_sim_batches SET after_event_id=%s WHERE id=%s", (after_ev, bid))
    return {"student": sid, "batch": bid, "pattern": body.pattern, "weeks": weeks,
            "day": round(w.clock(sid), 2), "version": w.latest(sid)[0],
            "line": f"{body.weeks} week(s) written to {sid}'s own record. Their screens now show it; undo removes it."}


@router.post("/{sid}/undo")
def undo(sid: str) -> dict:
    """Remove the latest live batch: its answers, plan versions, week log, and put the clock back."""
    _ensure()
    w = _known(sid)
    with db.cursor() as cur:
        cur.execute("SELECT * FROM p1_sim_batches WHERE student_id=%s ORDER BY id DESC LIMIT 1", (sid,))
        b = cur.fetchone()
    if not b:
        raise HTTPException(404, "no live run to undo for this student")
    with w.lock:
        after_ev = b.get("after_event_id")
        if after_ev is not None:
            latest_ev = max((e.event_id for e in w.store.events(sid)), default=0)
            if latest_ev > after_ev:
                raise HTTPException(409, "the student answered after this run; undo would delete their answers")
        w.store.db.execute("DELETE FROM evidence_log WHERE student_id=? AND event_id>?", (sid, b["before_event_id"]))
        w.store.db.execute("DELETE FROM plan_versions WHERE student_id=? AND version>?", (sid, b["before_version"]))
        w.store.db.commit()
        with db.cursor() as cur:
            cur.execute("DELETE FROM p1_explanations WHERE student_id=%s AND version>%s", (sid, b["before_version"]))
            cur.execute("DELETE FROM p1_week_log WHERE batch_id=%s", (b["id"],))
            cur.execute("DELETE FROM p1_sim_batches WHERE id=%s", (b["id"],))
        w.set_clock(sid, b["before_clock"])
        w.store.forget_cached(sid)
        w._at(sid)
        w.store.replay(sid)
    return {"student": sid, "undone": b["id"], "day": round(w.clock(sid), 2), "version": w.latest(sid)[0]}


@router.get("/{sid}")
def status(sid: str) -> dict:
    _ensure()
    _known(sid)
    with db.cursor() as cur:
        cur.execute("SELECT id, pattern, weeks, created_at FROM p1_sim_batches WHERE student_id=%s ORDER BY id DESC", (sid,))
        rows = cur.fetchall()
    return {"student": sid, "batches": [{**r, "created_at": r["created_at"].isoformat()} for r in rows],
            "patterns": list(PATTERNS)}


def past_weeks(sid: str) -> list[dict]:
    """The student's finished weeks, newest first, each block and item with its outcome (done, failed, missed)."""
    _ensure()
    with db.cursor() as cur:
        cur.execute("SELECT week_no, start_day, quality, version_from, version_to, blocks, summary FROM p1_week_log "
                    "WHERE student_id=%s ORDER BY start_day DESC, id DESC", (sid,))
        rows = cur.fetchall()
    return [{"week": r["week_no"], "start_day": round(r["start_day"], 2), "version_from": r["version_from"],
             "version_to": r["version_to"], "blocks": r["blocks"], "summary": r["summary"]} for r in rows]
