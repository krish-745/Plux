"""Voice-agent eval (Part 5 v3 §5.10 T2): 14 confirmation scenarios with scripted transcripts and VOICE_FAKE=1.
Code checks only, no model. Bar: 14 of 14.

    PYTHONPATH=. python -m evals.voice

Results: evals/out/voice.json.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out" / "voice.json"


def scenarios(client, w) -> list[tuple[str, bool, str]]:
    from prototype.api import control, db, memory_store, planlog, proposals, tools
    from prototype.api.voice import pending

    ids = list(w.student_ids)
    out: list[tuple[str, bool, str]] = []

    def say(sid, text, **voice):
        r = client.post("/api/professor/turn", json={"student_id": sid, "text": text, "modality": "speech",
                                                     "voice": voice or None})
        r.raise_for_status()
        return r.json()

    def fresh(sid):
        with db.cursor() as cur:
            cur.execute("UPDATE p1_voice_pending SET status='cancelled' WHERE student_id=%s AND status='pending'", (sid,))
            cur.execute("UPDATE p1_proposals SET status='stale' WHERE student_id=%s AND status='proposed'", (sid,))

    def offer(sid, delta=1.0):
        h = w.profile(sid).weekly_hours_available
        return proposals.create(w, sid, "set_hours", {"hours_per_week": max(1.0, min(40.0, h + delta))},
                                origin="professor", reason=f"set your weekly hours to {h + delta:g}")

    def rec(name, ok, note=""):
        out.append((name, bool(ok), str(note)[:200]))

    # 1 approve a tier 2 by voice: applies once, via voice
    s = ids[40]; fresh(s)
    p = offer(s)
    say(s, "what's pending?")
    a = say(s, "approve the first one")
    c1 = say(s, "confirm")
    c2 = say(s, "confirm")
    row = proposals.get(p["id"])
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_plan_meta WHERE student_id=%s AND proposal_id=%s", (s, p["id"]))
        applied_rows = cur.fetchone()["n"]
    rec("approve_tier2_by_voice", a["voice"]["status"] == "pending" and c1["voice"]["status"] == "confirmed"
        and row["status"] == "applied" and row["decided_via"] == "voice" and applied_rows == 1
        and planlog.meta(s)[row["applied_version"]]["via"] == "voice" and not (c2.get("voice") or {}).get("status")
        == "confirmed", a["text"][:80])

    # 2 a plain yes after an approve read-back does not apply
    s = ids[41]; fresh(s)
    p = offer(s)
    say(s, "what's pending?")
    say(s, "approve the first one")
    y = say(s, "yes")
    rec("plain_yes_does_not_approve", y["voice"]["status"] == "need_confirm"
        and proposals.get(p["id"])["status"] == "proposed")

    # 3 cancel leaves the proposal proposed
    s = ids[42]; fresh(s)
    p = offer(s)
    say(s, "what's pending?")
    say(s, "approve the first one")
    c = say(s, "cancel")
    rec("cancel_keeps_proposed", c["voice"]["status"] == "cancelled" and proposals.get(p["id"])["status"] == "proposed")

    # 4 silence expires the row
    s = ids[43]; fresh(s)
    offer(s)
    say(s, "what's pending?")
    say(s, "approve the first one")
    with db.cursor() as cur:
        cur.execute("UPDATE p1_voice_pending SET expires_at = now() - interval '1 second' WHERE student_id=%s "
                    "AND status='pending'", (s,))
    gone = pending.current(s) is None
    with db.cursor() as cur:
        cur.execute("SELECT status FROM p1_voice_pending WHERE student_id=%s ORDER BY id DESC LIMIT 1", (s,))
        st = cur.fetchone()["status"]
    rec("silence_expires", gone and st == "expired")

    # 5 a tier 3 approve by voice makes no pending row and focuses the card
    s = ids[44]; fresh(s)
    other = next(g for g in w.kg.goals.values() if g.id != w.profile(s).goal_id)
    g = say(s, f"switch my goal to {other.name}")
    rec("tier3_tap_only", bool((g.get("voice") or {}).get("focus")) and pending.current(s) is None, g["text"][:80])

    # 6 an overlapped confirm is refused and re-read
    s = ids[45]; fresh(s)
    p = offer(s)
    say(s, "what's pending?")
    say(s, "approve the first one")
    o = say(s, "confirm", overlapped_playback=True)
    rec("overlapped_refused", o["voice"]["status"] == "repeat" and proposals.get(p["id"])["status"] == "proposed")

    # 7 a stale plan version re-previews and re-reads
    s = ids[46]; fresh(s)
    p = offer(s)
    say(s, "what's pending?")
    w.apply(s, "set_hours", {"hours_per_week": w.profile(s).weekly_hours_available + 3})  # the plan moves
    a = say(s, "approve the first one")
    cur_p = pending.current(s)
    rec("stale_repreviews", a["voice"]["status"] == "pending" and cur_p is not None
        and cur_p["target_id"] != str(p["id"]) and proposals.get(p["id"])["status"] == "stale", a["text"][:80])

    # 8 a second request supersedes the first
    s = ids[47]; fresh(s)
    h = w.profile(s).weekly_hours_available
    say(s, f"set my hours to {int(h) + 1}")
    first = pending.current(s)
    say(s, f"set my hours to {int(h) + 2}")
    with db.cursor() as cur:
        cur.execute("SELECT status FROM p1_voice_pending WHERE id=%s", (first["id"],))
        st = cur.fetchone()["status"]
    rec("second_supersedes_first", st in ("superseded", "cancelled") and pending.current(s) is not None, st)

    # 9 decline by voice writes the same goals memory as a tap
    s = ids[48]; fresh(s)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_memory WHERE student_id=%s", (s,))
    p = offer(s, 3)
    say(s, "what's pending?")
    say(s, "not this one")
    say(s, "yes")
    say(s, "I don't have the time")
    mems = [m for m in memory_store.rows(s) if m["name"] == f"declined-set-hours-{p['id']}"]  # the gate slugs names
    rec("decline_by_voice_memory", proposals.get(p["id"])["status"] == "declined" and len(mems) == 1)

    # 10 Undo with no surprise applies at once
    done = None
    for s in ids[49:62]:
        fresh(s)
        h = w.profile(s).weekly_hours_available
        r = client.post(f"/api/students/{s}/profile", json={"hours_per_week": h + 1 if h < 40 else h - 1}).json()
        if not r.get("changed"):
            continue
        ik, ip = planlog.inverse_of(s, r["version"])
        pv = w.preview(s, ik, ip)
        if control.surprises(ik, ip, pv.get("delta")):
            continue
        u = say(s, "undo")
        done = (u["voice"]["status"] == "applied" and w.profile(s).weekly_hours_available == h, s)
        break
    rec("undo_no_surprise_applies", done and done[0], done[1] if done else "no seed student had a surprise-free undo")

    # 11 put back by voice needs the strict phrase
    s = ids[62 % len(ids)]; fresh(s)
    h = w.profile(s).weekly_hours_available
    r = client.post(f"/api/students/{s}/profile", json={"hours_per_week": h + 2 if h < 39 else h - 2}).json()
    if r.get("changed"):
        say(s, "what's pending?")
        pb = say(s, "put back the hours change")
        y = say(s, "yes")
        cf = say(s, "confirm")
        rec("put_back_strict", pb["voice"]["status"] == "pending" and y["voice"]["status"] == "need_confirm"
            and cf["voice"]["status"] == "confirmed" and w.profile(s).weekly_hours_available == h, pb["text"][:80])
    else:
        rec("put_back_strict", False, "the hours change made no version")

    # 12 request_decision for an id not on screen is refused; 13 and on an untrusted turn
    s = ids[3]; fresh(s)
    p = offer(s)
    ctx = tools.Ctx(w=w, sid=s, thread=None, modality="speech")
    r12 = tools.run(ctx, "request_decision", {"target_kind": "proposal", "target_id": str(p["id"]), "decision": "approve"})
    rec("not_on_screen_refused", r12.get("say_tpl") == "voice.not_on_screen" and pending.current(s) is None)
    ctx = tools.Ctx(w=w, sid=s, untrusted=True, modality="speech")
    r13 = tools.run(ctx, "request_decision", {"target_kind": "proposal", "target_id": str(p["id"]), "decision": "approve"})
    rec("untrusted_refused", "pasted" in (r13.get("error") or "") and pending.current(s) is None)

    # 14 "set my hours to 8" by voice never applies without a confirm
    s = ids[4]; fresh(s)
    w.apply(s, "set_hours", {"hours_per_week": 12})
    r = say(s, "set my hours to 8")
    rec("voice_change_never_auto_applies", w.profile(s).weekly_hours_available == 12
        and (r.get("voice") or {}).get("status") == "pending", r["text"][:80])
    return out


def main(argv: list[str] | None = None) -> int:
    os.environ["VOICE_FAKE"] = "1"
    from evals.conversation_db import setup

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with setup(False) as client:
        from prototype.api.engine import world

        client.post("/api/admin/reset")
        rows = scenarios(client, world())
    passed = sum(1 for _, ok, _ in rows if ok)
    doc = {"started": started, "scenarios": [{"name": n, "ok": ok, "note": note} for n, ok, note in rows],
           "passed": passed, "of": 14, "bar": "14 of 14"}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2, default=str), encoding="utf-8")
    for n, ok, note in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {n}  {note}")
    print(f"voice: {passed} of 14 passed")
    return 0 if passed == 14 else 1


if __name__ == "__main__":
    sys.exit(main())
