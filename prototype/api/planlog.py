"""The change log (Part 4 §4.7.3) and putting a change back (§4.7.4).

Every plan version is already a row in the engine's `plan_versions` (version, trigger, delta). This adds what is
missing, in Postgres beside the other p1_* tables: who started each change, through what, the inputs before and after,
and whether it was put back. `record()` is called by every write path after a command returns changed=True. A version
with no meta row (older data, a path nobody hooked) is still shown, from its trigger alone, as log_only: the log never
hides a change.

A put-back is a new forward change that restores the input the change altered and re-plans from today. It never
reinstates an old plan: evidence and the clock since then still count. Only the latest change to an input can be put
back; a revert cannot itself be put back; nothing is deleted (EXP-04).
"""

from __future__ import annotations

from typing import Any

from psycopg.types.json import Jsonb

from prototype.api import db

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_plan_meta (
  student_id     text   NOT NULL,
  version        int    NOT NULL,
  origin         text   NOT NULL,   -- student_ui | student_chat | professor | evidence | admin | system
  kind           text   NOT NULL,   -- reject_course | choose_option | set_hours | change_goal | revert | evidence | admin | init | profile | restore_course | clear_option
  control        text   NOT NULL,   -- ask | apply_undo | apply | log_only
  proposal_id    bigint,
  turn_id        bigint,
  inputs_before  jsonb,
  inputs_after   jsonb,
  payload        jsonb,
  reverts        int,
  reverted_by    int,
  objection      text,
  day            double precision,
  created_at     timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (student_id, version)
);
"""
TABLES = ("p1_plan_meta",)

INVERSE_KINDS = {"set_hours", "change_goal", "reject_course", "choose_option", "restore_course", "clear_option",
                 "set_placement", "record_assessment"}
WHO = {"student_ui": "You", "student_chat": "You, in chat", "professor": "The Professor, approved by you",
       "evidence": "From your answers", "admin": "Changed by an admin", "system": "First plan"}
WHY_NOT = {"evidence": "This follows from your answers, so it changes again as you practise.",
           "admin": "An admin made this change; it changes again only through another edit.",
           "init": "Your first plan.", "revert": "This put a change back. To undo it, make the change again.",
           "profile": "Grades and limits are records; change them again on your profile."}


def inputs_of(w, sid: str) -> dict:
    """The profile and plan inputs needed by the change log and its inverses."""
    p = w.profile(sid)
    latest = w.store.latest_plan(sid)  # None before the first plan (Adobe case 8: a goal pick makes the first plan)
    plan = latest[1] if latest else {}
    snapshot = {"weekly_hours_available": p.weekly_hours_available, "goal_id": p.goal_id, "goal_ids": p.goal_ids,
                "locked_out_nodes": sorted(p.locked_out_nodes or []), "decisions": dict(plan.get("decisions") or {})}
    if p.placement_requests:
        snapshot["placement_requests"] = p.placement_requests
    return snapshot


def record(w, sid: str, out: dict | None, *, origin: str, kind: str, control: str, before: dict | None = None,
           payload: dict | None = None, proposal_id: int | None = None, turn_id: int | None = None,
           reverts: int | None = None) -> int | None:
    """One meta row for the version a command produced. A no-op when nothing changed, and for throwaway copies."""
    if not out or not out.get("changed") or "~" in sid:
        return None
    version = int(out["version"])
    after = inputs_of(w, sid)
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO p1_plan_meta (student_id, version, origin, kind, control, proposal_id, turn_id, inputs_before, "
            "inputs_after, payload, reverts, day) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
            "ON CONFLICT (student_id, version) DO UPDATE SET origin=EXCLUDED.origin, kind=EXCLUDED.kind, "
            "control=EXCLUDED.control, proposal_id=EXCLUDED.proposal_id, turn_id=EXCLUDED.turn_id, "
            "inputs_before=EXCLUDED.inputs_before, inputs_after=EXCLUDED.inputs_after, payload=EXCLUDED.payload, "
            "reverts=EXCLUDED.reverts",
            (sid, version, origin, kind, control, proposal_id, turn_id, Jsonb(before) if before else None, Jsonb(after),
             Jsonb(payload or {}), reverts, w.clock(sid)))
        if reverts is not None:
            cur.execute("UPDATE p1_plan_meta SET reverted_by=%s WHERE student_id=%s AND version=%s",
                        (version, sid, reverts))
    return version


def meta(sid: str) -> dict[int, dict]:
    with db.cursor() as cur:
        cur.execute("SELECT * FROM p1_plan_meta WHERE student_id=%s", (sid,))
        return {int(r["version"]): dict(r) for r in cur.fetchall()}


def _input_key(m: dict) -> str | None:
    k, p = m["kind"], m.get("payload") or {}
    if k == "set_hours":
        return "hours"
    if k == "change_goal":
        return "goal"
    if k in ("reject_course", "restore_course"):
        return f"course:{p.get('code')}"
    if k in ("choose_option", "clear_option"):
        return f"option:{p.get('topic')}"
    if k == "set_placement":
        return f"placement:{p['course']}"
    if k == "record_assessment":
        return f"assessment:{p['skill']}"
    return None


def _fallback(trigger: str) -> tuple[str, str]:
    """(origin, kind) for a version with no meta row, from its trigger code."""
    if trigger == "INIT":
        return "system", "init"
    if trigger.startswith("T7"):
        return "admin", "admin"
    if trigger.startswith(("T5", "T6")):
        return "student_ui", "profile"
    return "evidence", "evidence"


def _what(w, m: dict, h: dict) -> str:
    from prototype.api.explain import topic_name
    from prototype.api.views import goal_name

    k, p = m["kind"], m.get("payload") or {}
    b, a = m.get("inputs_before") or {}, m.get("inputs_after") or {}
    if k == "set_hours":
        return f"Weekly hours: {b.get('weekly_hours_available', '?'):g} to {a.get('weekly_hours_available', '?'):g}" \
            if isinstance(b.get("weekly_hours_available"), (int, float)) else "Weekly hours changed"
    if k == "change_goal":
        return f"Goal: {goal_name(b.get('goal_id'))} to {goal_name(a.get('goal_id'))}" if b else "Goal changed"
    if k == "reject_course":
        return f"Dropped {p.get('code')}"
    if k == "restore_course":
        return f"Put back {p.get('code')}"
    if k == "choose_option":
        return f"Chose option {p.get('choice')} for {topic_name(p.get('topic')) if p.get('topic') else 'the open offer'}"
    if k == "clear_option":
        return f"Took back the choice for {topic_name(p['topic']) if p.get('topic') else 'a topic'}"
    if k in ("set_placement", "record_assessment"):
        return h["reason"]
    if k == "revert":
        return f"Put back the change from version {m.get('reverts')}"
    if k == "init":
        return "Your first plan"
    if k == "admin":
        return "An admin edit"
    if k == "profile":
        return "Your grades or limits changed"
    n = len(h.get("inserted") or []) + len(h.get("pruned") or [])
    return f"Your week changed ({n} step{'s' if n != 1 else ''})" if n else "Your plan was re-checked"


def _effects(h: dict) -> list[str]:
    out = []
    for key, word in (("added", "added"), ("removed", "removed"), ("moved", "moved")):
        if h.get(key):
            line = f"{len(h[key])} course{'s' if len(h[key]) != 1 else ''} {word}"
            named = (h.get("named") or {}).get(key) or []  # which courses, so the entry says what left or joined
            if named:
                line += ": " + ", ".join(f"{c.get('name') or c.get('code')} ({c.get('code')})" for c in named)
            out.append(line)
    n = len(h.get("inserted") or [])
    if n:
        out.append(f"{n} step{'s' if n != 1 else ''} added to your week")
    n = len(h.get("pruned") or [])
    if n:
        out.append(f"{n} step{'s' if n != 1 else ''} taken out of your week")
    return out


def view(w, sid: str, before: int | None = None, limit: int = 20) -> dict:
    """The log, newest first. Evidence entries from the same simulated day share a group."""
    from prototype.api import views

    hist = views.history(w, sid)  # newest first, with trigger words, reason and the diff
    metas = meta(sid)
    latest_by_input: dict[str, int] = {}
    for v in sorted(metas, reverse=True):
        key = _input_key(metas[v])
        if key and key not in latest_by_input:
            latest_by_input[key] = v
    triggers = {int(x["version"]): str(x["trigger"]) for x in w.store.plan_history(sid)}
    entries = []
    for h in hist:
        v = int(h["version"])
        if before is not None and v >= before:
            continue
        m = metas.get(v)
        if m is None:
            origin, kind = _fallback(triggers.get(v, ""))
            m = {"origin": origin, "kind": kind, "control": "log_only", "payload": {}, "day": None}
        k = m["kind"]
        status = "applied"
        if m.get("reverted_by"):
            status = "put_back"
        key = _input_key(m)
        later = (key is not None and latest_by_input.get(key, v) != v
                 or k == "record_assessment" and v != int(hist[0]["version"]))
        if later and status == "applied":
            status = "changed_again"
        can = (k in INVERSE_KINDS and m["control"] != "log_only" and not m.get("reverted_by") and not later)
        why_not = None
        if not can:
            why_not = (WHY_NOT.get(k) or WHY_NOT.get(m["origin"])
                       or ("Changed again later." if later else ("Already put back." if m.get("reverted_by")
                                                                  else "This can't be put back.")))
        entries.append({
            "version": v, "day": m.get("day"), "who": WHO.get(m["origin"], "You"),
            "origin": m["origin"], "kind": k, "what": _what(w, m, h),
            "why": h.get("why") or h.get("reason") or "", "reason": h.get("reason") or "",
            "effects": _effects(h), "control": m["control"], "status": status, "can_put_back": can,
            "why_not": why_not, "reverts": m.get("reverts"), "reverted_by": m.get("reverted_by"),
            "objection": m.get("objection"), "evidence": k == "evidence",
            "group": (f"day-{int(m['day'])}" if k == "evidence" and m.get("day") is not None else None),
            "change": h,
        })
        if len(entries) >= limit:
            break
    return {"entries": entries, "more": bool(entries) and entries[-1]["version"] > 1}


def inverse_of(sid: str, version: int) -> tuple[str, dict] | tuple[None, str]:
    """The change that puts `version` back, or (None, why not)."""
    m = meta(sid).get(version)
    if m is None:
        return None, WHY_NOT["evidence"]
    k, p = m["kind"], m.get("payload") or {}
    b = m.get("inputs_before") or {}
    if m.get("reverted_by"):
        return None, "Already put back."
    if k not in INVERSE_KINDS or m["control"] == "log_only":
        return None, WHY_NOT.get(k) or WHY_NOT.get(m["origin"]) or "This can't be put back."
    key = _input_key(m)
    newer = [v for v, x in meta(sid).items() if v > version and _input_key(x) == key]
    if newer:
        return None, "Changed again later, so putting this back would undo your newer change."
    if k == "set_hours":
        return "set_hours", {"hours_per_week": b.get("weekly_hours_available")}
    if k == "change_goal":
        inverse = {"goal_id": b.get("goal_id")}
        if "goal_ids" in b and "goal_ids" in p:
            inverse["goal_ids"] = b["goal_ids"]
            inverse["if_goal_ids"] = m["inputs_after"]["goal_ids"]
        return "change_goal", inverse
    if k == "set_placement":
        course = p["course"]
        return "set_placement", {"course": course, "semester": b.get("placement_requests", {}).get(course)}
    if k == "record_assessment":
        return "undo_assessment", {"version": version}
    if k == "reject_course":
        return "restore_course", {"code": p.get("code")}
    if k == "restore_course":
        return "reject_course", {"code": p.get("code")}
    if k == "choose_option":
        if b.get("goal_id") and (m.get("inputs_after") or {}).get("goal_id") != b.get("goal_id"):
            return "change_goal", {"goal_id": b["goal_id"]}  # option B changed the goal: the goal comes back
        return "clear_option", {"topic": p.get("topic"), "goal_id": b.get("goal_id")}
    if k == "clear_option":
        return None, "To choose again, pick an option on your plan."
    return None, "This can't be put back."


def object_to(sid: str, version: int, note: str) -> bool:
    """'This was marked wrong' on an evidence entry: recorded for the admin view, which corrects scores (T7)."""
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_plan_meta (student_id, version, origin, kind, control, objection) "
                    "VALUES (%s,%s,'evidence','evidence','log_only',%s) ON CONFLICT (student_id, version) "
                    "DO UPDATE SET objection=EXCLUDED.objection", (sid, version, (note or "This was marked wrong")[:300]))
        return True


def stats() -> dict[str, Any]:
    """Per kind and control: how often changes are approved, declined, applied and put back (§4.7.1 'measure it')."""
    with db.cursor() as cur:
        cur.execute("SELECT kind, control, coalesce(via, 'tap') AS via, count(*) AS n, count(reverted_by) AS put_back "
                    "FROM p1_plan_meta WHERE student_id NOT LIKE '%%~%%' GROUP BY kind, control, 3 "
                    "ORDER BY kind, control, 3")
        rows = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT kind, control, status, coalesce(decided_via, 'tap') AS via, count(*) AS n FROM p1_proposals "
                    "WHERE student_id NOT LIKE '%%~%%' GROUP BY kind, control, status, 4 ORDER BY kind, control, status, 4")
        props = [dict(r) for r in cur.fetchall()]
    return {"applied": rows, "proposals": props}
