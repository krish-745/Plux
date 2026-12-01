"""Plan changes the Professor proposes or the student asks for in chat (Part 4 §4.3, decision PC-12).

A proposal is a stored row, checked by a dry run on a copy of the student before anyone sees it (CHG-05), and applied
by the engine's own commands. Whether it needs a tap at all is decided by control.decide (§4.7.1):
- invalid     no card; the reply names the rule that blocks it and the nearest valid option (PROF-08);
- ask         a Change card: Accept, Reject (with a one-tap reason), Tell me more (CHG-04);
- apply_undo  applied at once, with Undo on the reply and Put back in the log.
Approving re-checks the plan version: if the plan moved, the old card goes stale and a fresh preview is shown.
Declining records the reason as a `goals` memory through the gate (CHG-06), so the Professor doesn't ask again.
A put-back is a `revert` proposal that runs the inverse change through the same path.
"""

from __future__ import annotations

import logging
from typing import Any

from psycopg.types.json import Jsonb

from prototype.api import control, db, planlog

log = logging.getLogger("funda.proposals")

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_proposals (
  id              bigserial PRIMARY KEY,
  student_id      text NOT NULL,
  thread_id       text,
  turn_id         bigint,
  origin          text NOT NULL,          -- professor | student_request | engine | student_ui
  tier            int  NOT NULL,
  kind            text NOT NULL,          -- reject_course | change_goal | choose_option | set_hours | revert
  payload         jsonb NOT NULL,
  reason          text NOT NULL,
  base_version    int  NOT NULL,
  check_result    jsonb NOT NULL,
  preview         jsonb,
  control         text NOT NULL,
  surprise        jsonb,
  status          text NOT NULL DEFAULT 'proposed',   -- proposed | applied | declined | stale | invalid | refused
  decline_reason  text,
  applied_version int,
  day             double precision,
  created_at      timestamptz NOT NULL DEFAULT now(),
  decided_at      timestamptz
);
CREATE INDEX IF NOT EXISTS p1_proposals_open ON p1_proposals (student_id) WHERE status = 'proposed';
"""
TABLES = ("p1_proposals",)

DECLINE_REASONS = {"not_enough_time": "Not enough time", "not_my_goal": "Not my goal right now",
                   "rather_choose": "I'd rather choose", "something_else": "Something else"}
STALE_DAYS = 7
PROFESSOR_PER_THREAD_PER_DAY = 2
COLS = ("id, student_id, thread_id, turn_id, origin, tier, kind, payload, reason, base_version, check_result, preview, "
        "control, surprise, status, decline_reason, applied_version, day, created_at, decided_at, decided_via")


def _meta_origin(origin: str) -> str:
    return {"student_request": "student_chat", "professor": "professor", "student_ui": "student_ui"}.get(origin,
                                                                                                         "student_chat")


def _name(c: str) -> str:
    from prototype.api.engine import world

    co = world().kg.courses.get(c)
    return f"{c} ({co.title})" if co is not None and getattr(co, "title", None) else str(c)


def get(pid: int) -> dict | None:
    with db.cursor() as cur:
        cur.execute(f"SELECT {COLS} FROM p1_proposals WHERE id=%s", (pid,))
        r = cur.fetchone()
    return dict(r) if r else None


def _set(pid: int, **fields: Any) -> dict:
    sets = ", ".join(f"{k}=%s" for k in fields)
    vals = [Jsonb(v) if isinstance(v, (dict, list)) else v for v in fields.values()]
    with db.cursor() as cur:
        cur.execute(f"UPDATE p1_proposals SET {sets} WHERE id=%s RETURNING {COLS}", (*vals, pid))
        return dict(cur.fetchone())


def expire(w, sid: str) -> int:
    """A proposal goes stale when the plan version moves, or after 7 simulated days."""
    v = w.latest(sid)[0]
    day = w.clock(sid)
    with db.cursor() as cur:
        cur.execute("UPDATE p1_proposals SET status='stale', decided_at=now() WHERE student_id=%s AND status='proposed' "
                    "AND (base_version <> %s OR coalesce(day, 0) < %s - %s) RETURNING id", (sid, v, day, STALE_DAYS))
        return len(cur.fetchall())


def open_for(w, sid: str) -> list[dict]:
    expire(w, sid)
    with db.cursor() as cur:
        cur.execute(f"SELECT {COLS} FROM p1_proposals WHERE student_id=%s AND status='proposed' ORDER BY id", (sid,))
        return [card(dict(r)) for r in cur.fetchall()]


def card(row: dict) -> dict:
    """What a reply, the dock and the desk show for one proposal."""
    pv = row.get("preview") or {}
    return {"id": row["id"], "kind": row["kind"], "payload": row["payload"], "reason": row["reason"],
            "tier": row["tier"], "control": row["control"], "status": row["status"],
            "surprise": row.get("surprise") or [], "surprise_words": control.surprise_words(
                row["kind"], row["payload"], row.get("surprise") or [], _name),
            "preview": control.preview_summary(pv.get("delta"), _name), "applied_version": row.get("applied_version"),
            "only_you": row["tier"] >= 3, "decline_reasons": DECLINE_REASONS}


def _refuse(sid: str, kind: str, payload: dict, origin: str, reason: str, why: str, thread_id, turn_id,
            base_version: int, day: float) -> dict:
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_proposals (student_id, thread_id, turn_id, origin, tier, kind, payload, reason, "
                    "base_version, check_result, control, status, day) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
                    "'ask','refused',%s) RETURNING id",
                    (sid, thread_id, turn_id, origin, control.TIER.get(kind, 2), kind, Jsonb(payload), reason,
                     base_version, Jsonb({"valid": False, "blocked_by": why}), day))
        pid = cur.fetchone()["id"]
    return {"status": "refused", "id": pid, "blocked_by": why}


UNTRUSTED_WHY = "not available on this turn: the message contains pasted text"
GOAL_WHY = "only you can change your goal; I can raise it, not propose it"
LIMIT_WHY = "two suggestions in one conversation is the limit"
WAITING_WHY = "a change of this kind is already waiting for you"


def dry_create(w, sid: str, kind: str, payload: dict, *, origin: str, reason: str = "", thread_id: str | None = None,
               turn_id: int | None = None, request_text: str = "", untrusted: bool = False,
               modality: str = "text") -> dict:
    """What `create` would return, with nothing written (LLM v2 step 5: the tool loop tells the model this, and the
    real create runs only when the turn commits). Same checks in the same order; proposals `expire` would stale are
    left out of the "already waiting" check. Returns {status, blocked_by?, nearest?, control?}."""
    if untrusted:
        return {"status": "refused", "blocked_by": UNTRUSTED_WHY}
    if origin == "professor" and kind == "change_goal":
        return {"status": "refused", "blocked_by": GOAL_WHY}
    run_kind, run_payload = kind, payload
    if kind == "revert":
        ik, ip = planlog.inverse_of(sid, int(payload["version"]))
        if ik is None:
            return {"status": "invalid", "blocked_by": ip}
        run_kind, run_payload = ik, ip
    v, day = w.latest(sid)[0], w.clock(sid)
    with db.cursor() as cur:
        if origin == "professor" and thread_id:
            cur.execute("SELECT count(*) AS n FROM p1_proposals WHERE student_id=%s AND thread_id=%s AND "
                        "origin='professor' AND day >= %s", (sid, thread_id, day - 1))
            if cur.fetchone()["n"] >= PROFESSOR_PER_THREAD_PER_DAY:
                return {"status": "refused", "blocked_by": LIMIT_WHY}
        cur.execute("SELECT id FROM p1_proposals WHERE student_id=%s AND kind=%s AND status='proposed' "
                    "AND base_version = %s AND coalesce(day, 0) >= %s - %s", (sid, kind, v, day, STALE_DAYS))
        if cur.fetchone() is not None and origin == "professor":
            return {"status": "refused", "blocked_by": WAITING_WHY}
    pv = w.preview(sid, run_kind, run_payload)
    if not pv["valid"]:
        return {"status": "invalid", "blocked_by": pv.get("blocked_by"), "nearest": pv.get("nearest")}
    ctl, _ = control.decide("revert" if kind == "revert" else kind, "revert" if kind == "revert" else origin,
                            request_text, run_payload, pv, _aliases(w), effect_kind=run_kind, modality=modality)
    return {"status": "applied" if ctl == "apply_undo" else "proposed", "control": ctl}


def create(w, sid: str, kind: str, payload: dict, *, origin: str, reason: str = "", thread_id: str | None = None,
           turn_id: int | None = None, request_text: str = "", untrusted: bool = False,
           modality: str = "text") -> dict:
    """Preview, decide the control, store, and apply at once when the control is apply_undo.
    Returns {status: invalid | proposed | applied | refused | stale, id?, card?, blocked_by?, nearest?, entry?}."""
    expire(w, sid)
    base_version, day = w.latest(sid)[0], w.clock(sid)
    if untrusted:
        return _refuse(sid, kind, payload, origin, reason, UNTRUSTED_WHY, thread_id, turn_id, base_version, day)
    if origin == "professor" and kind == "change_goal":
        return _refuse(sid, kind, payload, origin, reason, GOAL_WHY, thread_id, turn_id, base_version, day)
    run_kind, run_payload, tier = kind, payload, control.TIER.get(kind, 2)
    if kind == "revert":
        ik, ip = planlog.inverse_of(sid, int(payload["version"]))
        if ik is None:
            return {"status": "invalid", "blocked_by": ip}
        run_kind, run_payload = ik, ip
        orig = planlog.meta(sid).get(int(payload["version"])) or {}
        tier = control.TIER.get(orig.get("kind", ""), 2)
        payload = {**payload, "run_kind": ik, "run_payload": ip}
    with db.cursor() as cur:
        if origin == "professor" and thread_id:
            cur.execute("SELECT count(*) AS n FROM p1_proposals WHERE student_id=%s AND thread_id=%s AND "
                        "origin='professor' AND day >= %s", (sid, thread_id, day - 1))
            if cur.fetchone()["n"] >= PROFESSOR_PER_THREAD_PER_DAY:
                return {"status": "refused", "blocked_by": LIMIT_WHY}
        cur.execute("SELECT id, origin FROM p1_proposals WHERE student_id=%s AND kind=%s AND status='proposed'",
                    (sid, kind))
        same = cur.fetchone()
        if same is not None:
            if origin == "professor":
                return {"status": "refused", "blocked_by": WAITING_WHY}
            cur.execute("UPDATE p1_proposals SET status='stale', decided_at=now() WHERE id=%s", (same["id"],))
    pv = w.preview(sid, run_kind, run_payload)
    check = {"valid": pv["valid"], "blocked_by": pv.get("blocked_by"), "nearest": pv.get("nearest")}
    if not pv["valid"]:
        with db.cursor() as cur:
            cur.execute("INSERT INTO p1_proposals (student_id, thread_id, turn_id, origin, tier, kind, payload, reason, "
                        "base_version, check_result, control, status, day) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
                        "'ask','invalid',%s) RETURNING id",
                        (sid, thread_id, turn_id, origin, tier, kind, Jsonb(payload), reason, base_version,
                         Jsonb(check), day))
            pid = cur.fetchone()["id"]
        return {"status": "invalid", "id": pid, "blocked_by": pv.get("blocked_by"), "nearest": pv.get("nearest")}
    ctl, found = control.decide("revert" if kind == "revert" else kind,
                                "revert" if kind == "revert" else origin, request_text, run_payload, pv,
                                _aliases(w), effect_kind=run_kind, modality=modality)
    with db.cursor() as cur:
        cur.execute(f"INSERT INTO p1_proposals (student_id, thread_id, turn_id, origin, tier, kind, payload, reason, "
                    f"base_version, check_result, preview, control, surprise, day) "
                    f"VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING {COLS}",
                    (sid, thread_id, turn_id, origin, tier, kind, Jsonb(payload), reason, base_version, Jsonb(check),
                     Jsonb({"delta": pv.get("delta")}), ctl, Jsonb(found), day))
        row = dict(cur.fetchone())
    if ctl == "apply_undo":
        return apply_row(w, row)
    return {"status": "proposed", "id": row["id"], "card": card(row)}


def _aliases(w) -> dict[str, str]:
    """Course names a student may type for a code ('data structures' for CSX06): the catalogue titles."""
    out = {}
    for code, c in w.kg.courses.items():
        t = getattr(c, "title", None)
        if t:
            out[str(t).lower()] = code
    return out


def apply_row(w, row: dict) -> dict:
    """Run a stored proposal on the live student. A moved plan makes it stale and previews again."""
    sid = row["student_id"]
    if w.latest(sid)[0] != row["base_version"]:
        _set(row["id"], status="stale", decided_at="now")
        fresh = create(w, sid, row["kind"], {k: v for k, v in row["payload"].items() if k not in ("run_kind",
                                                                                                    "run_payload")},
                       origin=row["origin"], reason=row["reason"], thread_id=row["thread_id"], turn_id=row["turn_id"])
        return {**fresh, "stale": row["id"]}
    p = row["payload"]
    kind = p.get("run_kind") or row["kind"]
    payload = p.get("run_payload") or p
    before = planlog.inputs_of(w, sid)
    out = w.apply(sid, kind, payload)
    if not out.get("valid"):
        _set(row["id"], status="invalid", check_result={"valid": False, "blocked_by": out.get("blocked_by")},
             decided_at="now")
        return {"status": "invalid", "id": row["id"], "blocked_by": out.get("blocked_by")}
    reverts = int(p["version"]) if row["kind"] == "revert" else None
    version = planlog.record(w, sid, out, origin=_meta_origin(row["origin"]),
                             kind="revert" if reverts else kind, control=row["control"], before=before,
                             payload=payload, proposal_id=row["id"], turn_id=row["turn_id"], reverts=reverts)
    with db.cursor() as cur:
        cur.execute("UPDATE p1_proposals SET status='applied', applied_version=%s, decided_at=now() WHERE id=%s",
                    (version or out.get("version"), row["id"]))
    if reverts:
        orig = planlog.meta(sid).get(reverts) or {}
        if orig.get("origin") == "professor":  # rule 5: so the Professor doesn't suggest it again
            _memory(sid, "goals", f"put-back-{orig.get('kind')}-{reverts}",
                    f"Put back the Professor's change: {orig.get('kind', 'a change').replace('_', ' ')}.")
    from prototype.api import views

    return {"status": "applied", "id": row["id"], "version": version or out.get("version"),
            "changed": bool(out.get("changed")),
            "change": views.change_card(w, sid, out["version"]) if out.get("changed") else None,
            "card": card(get(row["id"]))}


def approve(w, sid: str, pid: int) -> dict:
    row = get(pid)
    if row is None or row["student_id"] != sid:
        return {"status": "missing"}
    if row["status"] != "proposed":
        return {"status": row["status"], "id": pid}
    return apply_row(w, row)


def decline(w, sid: str, pid: int, reason: str = "something_else", note: str = "") -> dict:
    row = get(pid)
    if row is None or row["student_id"] != sid or row["status"] != "proposed":
        return {"status": "missing"}
    words = DECLINE_REASONS.get(reason, DECLINE_REASONS["something_else"])
    _set(pid, status="declined", decline_reason=reason, decided_at="now")
    p = row["payload"]
    what = {"reject_course": f"dropping {p.get('code')}", "change_goal": f"switching goal to {p.get('goal_id')}",
            "set_hours": f"changing weekly hours to {p.get('hours_per_week')}",
            "choose_option": f"option {p.get('choice')}"}.get(row["kind"], row["kind"].replace("_", " "))
    _memory(sid, "goals", f"declined-{row['kind']}-{pid}", f"Declined {what}: {words.lower()}.")
    return {"status": "declined", "id": pid}


def _memory(sid: str, type_: str, name: str, desc: str) -> None:
    from prototype.api import memory_store

    row, why = memory_store.save(sid, {"type": type_, "name": name, "description": desc[:149], "body": desc},
                                 origin="stated", actor="code")
    if row is None:
        log.info("decline memory not saved: %s", why)


def put_back(w, sid: str, version: int, turn_id: int | None = None) -> dict:
    """§4.7.4: a revert is a proposal of its own, previewed, applied with Undo when nothing surprising moves."""
    return create(w, sid, "revert", {"version": int(version)}, origin="student_ui", reason="put back", turn_id=turn_id)


def lines_for_context(w, sid: str) -> list[str]:
    """Open proposals for V: ids and one line each, so the Professor doesn't repeat itself."""
    return [f"#{c['id']} {c['kind']} {c['payload']}: {c['reason']}"[:160] for c in open_for(w, sid)]
