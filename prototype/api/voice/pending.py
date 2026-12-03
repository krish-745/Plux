"""The confirmation step for decisions made by voice (Part 5 v3 §5.5, decision PC-19).

The model may ask for a decision; only code applies it, and only after a read-back that code writes and a confirm that
code recognises. One pending row per student; a new request supersedes the old. Expiry is lazy: every path that reads
or creates a pending row first expires this student's rows past their time, in the same transaction.

Strict decisions (approve, a change asked for by voice, put back, Undo with a surprise) need the confirm word; a plain
"yes" is enough for decline, an objection and the onboarding read-back. A confirm that began while the read-back was
still playing is refused and the read-back said once more: the Professor's own voice must never confirm itself.
Tier 3 (goals, option B) is never voice: the card is focused and the student taps.
"""

from __future__ import annotations

import time
from typing import Any

from psycopg.types.json import Jsonb

from prototype.api import control, db, planlog, proposals
from prototype.api.speech import lines, spoken
from prototype.api.speech.config import get_speech_settings
from prototype.api.speech.normalise import speakable

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_voice_pending (
  id            bigserial PRIMARY KEY,
  student_id    text NOT NULL,
  thread_id     text,
  turn_id       text,
  target_kind   text NOT NULL,          -- proposal | log_entry | undo | objection
  target_id     text NOT NULL,
  decision      text NOT NULL,          -- approve | decline | put_back | undo | object
  strict        boolean NOT NULL,
  readback      text NOT NULL,
  base_version  int,
  step          text NOT NULL DEFAULT 'confirm',   -- confirm | reason (a confirmed decline waits for its reason)
  repeats       int NOT NULL DEFAULT 0,
  status        text NOT NULL DEFAULT 'pending',   -- pending | confirmed | cancelled | expired | superseded | refused
  reason        text,
  confirmed_by  text,
  transcript    text,
  detail        jsonb,
  created_at    timestamptz NOT NULL DEFAULT now(),
  expires_at    timestamptz NOT NULL,
  decided_at    timestamptz
);
CREATE UNIQUE INDEX IF NOT EXISTS p1_voice_pending_one ON p1_voice_pending (student_id) WHERE status = 'pending';
ALTER TABLE p1_proposals ADD COLUMN IF NOT EXISTS decided_via text;
ALTER TABLE p1_plan_meta ADD COLUMN IF NOT EXISTS via text;
"""
TABLES = ("p1_voice_pending",)
STRICT = {"approve", "put_back", "undo"}
LIST_TTL_S = 300
COLS = ("id, student_id, thread_id, turn_id, target_kind, target_id, decision, strict, readback, base_version, step, "
        "repeats, status, reason, confirmed_by, transcript, detail, created_at, expires_at")


def _expire(cur, sid: str) -> None:
    cur.execute("UPDATE p1_voice_pending SET status='expired', decided_at=now() WHERE student_id=%s "
                "AND status='pending' AND expires_at < now()", (sid,))


def current(sid: str) -> dict | None:
    with db.cursor() as cur:
        _expire(cur, sid)
        cur.execute(f"SELECT {COLS} FROM p1_voice_pending WHERE student_id=%s AND status='pending'", (sid,))
        r = cur.fetchone()
    return dict(r) if r else None


def _close(pid: int, status: str, reason: str | None = None, by: str | None = None,
           transcript: str | None = None) -> None:
    with db.cursor() as cur:
        cur.execute("UPDATE p1_voice_pending SET status=%s, reason=%s, confirmed_by=%s, transcript=%s, decided_at=now() "
                    "WHERE id=%s", (status, reason, by, transcript, pid))


# ---------------- what is on screen (list_open) ----------------

def list_open(w, sid: str, thread: dict | None = None) -> list[dict]:
    """Up to 3 items as the screen shows them: open proposals, the latest log entry that can be put back, the newest
    ready nudge. Remembered on the thread for five minutes, so 'the second one' can be checked against it."""
    from prototype.api import nudges

    items: list[dict] = []
    for c in proposals.open_for(w, sid):
        items.append({"kind": "proposal", "id": str(c["id"]), "one_line": c["reason"], "tier": c["tier"]})
    for e in planlog.view(w, sid, limit=5)["entries"]:
        if e["can_put_back"]:
            items.append({"kind": "log_entry", "id": str(e["version"]), "one_line": e["what"]})
            break
    ready = nudges.ready(sid)
    if ready:
        items.append({"kind": "nudge", "id": str(ready[-1]["id"]), "one_line": ready[-1]["text"]})
    items = [{"n": i, **x} for i, x in enumerate(items[:3], 1)]
    if thread:
        from prototype.api import threads

        threads.set_state(thread["id"], voice_listed=items, voice_listed_at=time.time())
    return items


def on_screen(thread: dict | None, target_kind: str, target_id: str, focused: dict | None = None) -> bool:
    """A voice decision may only touch an item the student can see: one list_open named in the last five minutes, or
    the focused card."""
    if focused and str(focused.get("id")) == str(target_id) and focused.get("kind") == target_kind:
        return True
    st = (thread or {}).get("state") or {}
    if time.time() - float(st.get("voice_listed_at") or 0) > LIST_TTL_S:
        return False
    return any(x["kind"] == target_kind and str(x["id"]) == str(target_id) for x in st.get("voice_listed") or [])


# ---------------- requesting a decision ----------------

def _store(sid: str, thread_id: str | None, turn_id: str | None, target_kind: str, target_id: str, decision: str,
           strict: bool, readback: str, base_version: int | None, detail: dict | None = None) -> dict:
    secs = get_speech_settings().confirm_seconds
    with db.cursor() as cur:
        with cur.connection.transaction():
            _expire(cur, sid)
            cur.execute("UPDATE p1_voice_pending SET status='superseded', decided_at=now() WHERE student_id=%s "
                        "AND status='pending'", (sid,))
            cur.execute(f"INSERT INTO p1_voice_pending (student_id, thread_id, turn_id, target_kind, target_id, "
                        f"decision, strict, readback, base_version, detail, expires_at) VALUES "
                        f"(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now() + make_interval(secs => %s)) RETURNING {COLS}",
                        (sid, thread_id, turn_id, target_kind, str(target_id), decision, strict, readback,
                         base_version, Jsonb(detail or {}), secs))
            row = dict(cur.fetchone())
    ref = f"pending:{row['id']}:readback"
    spoken.put(ref, sid, " ".join(speakable(readback)))
    return {"status": "pending", "pending_id": row["id"], "readback": readback, "readback_ref": ref,
            "strict": strict, "expires_at": row["expires_at"].isoformat(),
            "focus": {"kind": target_kind, "id": str(target_id)}}


def _tail(strict: bool) -> str:
    return lines.LINES["voice.say_confirm" if strict else "voice.say_yes"]


def request(w, sid: str, target_kind: str, target_id: str, decision: str, *, thread: dict | None = None,
            turn_id: str | None = None, note: str | None = None, check_screen: bool = True,
            focused: dict | None = None) -> dict:
    """Code's checks, then a pending row and a read-back. Returns the pending payload, or {status: refused, say}."""
    if check_screen and not on_screen(thread, target_kind, target_id, focused):
        return {"status": "refused", "say_tpl": "voice.not_on_screen"}
    tid = (thread or {}).get("id")
    if target_kind == "proposal":
        row = proposals.get(int(target_id))
        moved = row is not None and w.latest(sid)[0] != row["base_version"]
        if row is None or row["student_id"] != sid or not (row["status"] == "proposed"
                                                           or (row["status"] == "stale" and moved)):
            return {"status": "refused", "say_tpl": "voice.nothing_open"}
        if moved:  # the plan moved: preview again, read the fresh one
            fresh = proposals.create(w, sid, row["kind"], row["payload"], origin=row["origin"], reason=row["reason"],
                                     thread_id=row["thread_id"], modality="speech")
            if fresh.get("status") != "proposed":
                return {"status": "refused", "say": f"That changed since: {fresh.get('blocked_by') or 'it no longer applies'}."}
            row = proposals.get(fresh["id"])
        c = proposals.card(row)
        if decision == "approve":
            if row["tier"] >= 3:
                return {"status": "refused", "say_tpl": "voice.tap_only", "focus": {"kind": "proposal",
                                                                                   "id": str(row["id"])}}
            sw = c["surprise_words"]
            rb = f"To confirm: {row['reason']}." + (f" {sw}" if sw else "") + " " + _tail(True)
            return _store(sid, tid, turn_id, "proposal", str(row["id"]), "approve", True, rb, row["base_version"])
        if decision == "decline":
            rb = f"To confirm: you don't want this: {row['reason']}. " + _tail(False)
            return _store(sid, tid, turn_id, "proposal", str(row["id"]), "decline", False, rb, row["base_version"])
        return {"status": "refused", "say_tpl": "voice.nothing_open"}
    if target_kind in ("log_entry", "undo"):
        v = int(target_id)
        entry = next((e for e in planlog.view(w, sid, limit=40)["entries"] if e["version"] == v), None)
        if entry is None or not entry["can_put_back"]:
            return {"status": "refused", "say": (entry or {}).get("why_not") or "That change can't be put back."}
        ik, ip = planlog.inverse_of(sid, v)
        if ik is None:
            return {"status": "refused", "say": str(ip)}
        pv = w.preview(sid, ik, ip)
        if not pv["valid"]:
            return {"status": "refused", "say": f"I can't put that back: {pv.get('blocked_by')}."}
        found = control.surprises(ik, ip, pv.get("delta"))
        if target_kind == "undo" and not found:  # Undo with nothing surprising needs no confirm (§5.4)
            out = _put_back(w, sid, v, via="voice")
            return {"status": "applied", **out}
        sw = control.surprise_words(ik, ip, found, proposals._name)
        rb = f"To confirm: put back {entry['what'].lower()}." + (f" {sw}" if sw else "") + " " + _tail(True)
        return _store(sid, tid, turn_id, target_kind, str(v), "put_back" if target_kind == "log_entry" else "undo",
                      True, rb, w.latest(sid)[0])
    if target_kind == "objection":
        rb = "To confirm: you think that change came from an answer that was marked wrong. " + _tail(False)
        return _store(sid, tid, turn_id, "objection", str(target_id), "object", False, rb, None, {"note": note})
    return {"status": "refused", "say_tpl": "voice.nothing_open"}


# ---------------- confirming ----------------

def _put_back(w, sid: str, version: int, via: str) -> dict:
    out = proposals.put_back(w, sid, version)
    if out.get("status") == "proposed":  # the read-back already named the surprise, and the student confirmed it
        out = proposals.approve(w, sid, out["id"])
    if out.get("status") == "applied" and out.get("version"):
        with db.cursor() as cur:
            cur.execute("UPDATE p1_plan_meta SET via=%s WHERE student_id=%s AND version=%s", (via, sid, out["version"]))
            cur.execute("UPDATE p1_proposals SET decided_via=%s WHERE id=%s", (via, out.get("id")))
    return {"version": out.get("version"), "result": out.get("status"), "blocked_by": out.get("blocked_by")}


def confirm(w, sid: str, utterance: str = "", *, by: str = "voice", overlapped: bool = False,
            pending_id: int | None = None, strict_ok: bool | None = None) -> dict:
    """The next utterance (or a tap) on the pending row. Returns {status, say, ...}."""
    p = current(sid)
    if p is None or (pending_id is not None and p["id"] != pending_id):
        return {"status": "none", "say_tpl": "voice.expired"}
    if by == "voice":
        if overlapped:  # the Professor's own voice, or a student talking over it, must not confirm (§5.5 step 6)
            if p["repeats"] >= 1:
                _close(p["id"], "cancelled", "overlapped", by, utterance)
                return {"status": "cancelled", "say_tpl": "voice.cancelled"}
            with db.cursor() as cur:
                cur.execute("UPDATE p1_voice_pending SET repeats=repeats+1 WHERE id=%s", (p["id"],))
            return {"status": "repeat", "say_tpl": "voice.repeat_once", "readback_ref": f"pending:{p['id']}:readback",
                    "readback": p["readback"], "pending_id": p["id"], "strict": p["strict"]}
        if p["strict"] and not strict_ok:  # a plain yes never approves (§5.5)
            return {"status": "need_confirm", "say_tpl": "voice.say_confirm", "pending_id": p["id"], "strict": True}
    return _apply(w, sid, p, by, utterance)


def _apply(w, sid: str, p: dict, by: str, utterance: str) -> dict:
    d, target = p["decision"], p["target_id"]
    result: dict[str, Any]
    if d == "approve":
        out = proposals.approve(w, sid, int(target))
        if out.get("status") == "applied":
            with db.cursor() as cur:
                cur.execute("UPDATE p1_proposals SET decided_via=%s WHERE id=%s", (by, int(target)))
                if out.get("version"):
                    cur.execute("UPDATE p1_plan_meta SET via=%s WHERE student_id=%s AND version=%s",
                                (by, sid, out["version"]))
            row = proposals.get(int(target))
            say = f"Done. {row['reason'][0].upper() + row['reason'][1:]}." + \
                (" Say undo to put it back." if out.get("changed") else "")
        elif out.get("stale"):
            say = "Your plan moved since then, so here's a fresh look at that change on the card."
        else:
            say = f"I couldn't do that: {out.get('blocked_by') or 'it is no longer open'}."
        result = {"status": "confirmed" if out.get("status") == "applied" else "failed", "say": say, "apply": out}
    elif d == "decline":
        if p["step"] == "confirm":  # confirmed: now the reason, one tap or one word
            with db.cursor() as cur:
                cur.execute("UPDATE p1_voice_pending SET step='reason', strict=false, expires_at = now() + "
                            "make_interval(secs => %s) WHERE id=%s", (get_speech_settings().confirm_seconds, p["id"]))
            return {"status": "reason", "say_tpl": "voice.decline_reason", "pending_id": p["id"], "strict": False}
        result = {"status": "confirmed", "say_tpl": "voice.declined"}
    elif d in ("put_back", "undo"):
        out = _put_back(w, sid, int(target), via=by)
        result = {"status": "confirmed" if out["result"] == "applied" else "failed",
                  "say": "Done. That change is put back." if out["result"] == "applied" else
                  f"I couldn't put that back: {out.get('blocked_by')}.", "apply": out}
    elif d == "object":
        planlog.object_to(sid, int(target), ((p.get("detail") or {}).get("note") or utterance or
                                             "This was marked wrong")[:300])
        result = {"status": "confirmed", "say": "Thanks. An admin will look at it."}
    else:
        result = {"status": "failed", "say_tpl": "voice.nothing_open"}
    _close(p["id"], "confirmed" if result["status"] == "confirmed" else "refused", None, by, utterance)
    say = result.get("say") or lines.LINES.get(result.get("say_tpl", ""), "")
    ref = f"pending:{p['id']}:result"
    spoken.put(ref, sid, " ".join(speakable(say)))
    return {**result, "say": say, "result_ref": ref, "pending_id": p["id"]}


def give_reason(w, sid: str, reason: str, utterance: str = "", by: str = "voice") -> dict:
    """The decline's reason: a keyword match, else 'something else'. Writes the same goals memory as a tap."""
    p = current(sid)
    if p is None or p["decision"] != "decline":
        return {"status": "none"}
    proposals.decline(w, sid, int(p["target_id"]), reason or "something_else", utterance)
    with db.cursor() as cur:
        cur.execute("UPDATE p1_proposals SET decided_via=%s WHERE id=%s", (by, int(p["target_id"])))
    _close(p["id"], "confirmed", reason, by, utterance)
    say = lines.LINES["voice.declined"]
    spoken.put(f"pending:{p['id']}:result", sid, say)
    return {"status": "confirmed", "say": say, "result_ref": f"pending:{p['id']}:result", "pending_id": p["id"]}


def cancel(sid: str, reason: str = "cancel", by: str = "voice", pending_id: int | None = None) -> dict:
    p = current(sid)
    if p is None or (pending_id is not None and p["id"] != pending_id):
        return {"status": "none"}
    if p["decision"] == "decline" and p["step"] == "reason":  # declined already; the reason was skipped
        return give_reason_default(sid, p, by)
    _close(p["id"], "cancelled", reason, by)
    return {"status": "cancelled", "say_tpl": "voice.cancelled", "pending_id": p["id"]}


def give_reason_default(sid: str, p: dict, by: str) -> dict:
    from prototype.api.engine import world

    proposals.decline(world(), sid, int(p["target_id"]), "something_else")
    _close(p["id"], "confirmed", "something_else", by)
    return {"status": "confirmed", "say_tpl": "voice.declined", "pending_id": p["id"]}
