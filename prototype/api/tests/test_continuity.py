"""T155 (phase L, flag CONTINUITY_L): horizons, consented follow-ups, the weekly arc, Forget, reset. Offline, no model."""

from __future__ import annotations

import pytest

from prototype.api import behaviour, continuity, db, forget, jobs, memory_store, nudges, threads


def _sids(n: int = 3) -> list[str]:
    from prototype.api.engine import world

    return list(world().student_ids)[-n:]


@pytest.fixture(autouse=True)
def _flag_on(client, monkeypatch):
    monkeypatch.setenv("CONTINUITY_L", "1")
    for s in _sids():
        _clean(s)
    yield
    for s in _sids():
        _clean(s)


def _clean(sid: str) -> None:
    with db.cursor() as cur:
        for t in ("p1_memory", "p1_memory_tombstones", "p1_memory_log", "p1_instructions", "p1_followups",
                  "p1_weekly_arc", "p1_nudges", "p1_events"):
            cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_turns WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_threads WHERE student_id=%s", (sid,))
    set_clock(sid, 10.0)


def set_clock(sid: str, day: float) -> None:
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_clock (student_id, now_days) VALUES (%s,%s) ON CONFLICT (student_id) DO UPDATE "
                    "SET now_days=EXCLUDED.now_days", (sid, day))


def _m(name: str, desc: str, type_: str = "about", **kw) -> dict:
    return {"type": type_, "name": name, "description": desc, "body": desc, **kw}


def convo(sid: str, offer: str = "Want me to check in on graph problems on Friday?", yes: str = "yes please"):
    """A stored dock thread: Plux makes an offer, the student answers. Returns (thread id, offer id, yes id)."""
    t = threads.open_or_resume(sid)
    ids = []
    with db.cursor() as cur:
        for role, text in (("professor", offer), ("student", yes)):
            cur.execute("INSERT INTO p1_turns (student_id, session_id, role, text, thread_id) VALUES (%s,%s,%s,%s,%s) "
                        "RETURNING id", (sid, t["id"], role, text, t["id"]))
            ids.append(cur.fetchone()["id"])
    return t["id"], ids[0], ids[1]


def horizon_of(mid: int):
    with db.cursor() as cur:
        cur.execute("SELECT horizon, expires_day FROM p1_memory WHERE id=%s", (mid,))
        return dict(cur.fetchone())


# ---------------- horizons ----------------

def test_each_horizon_gets_its_end_and_a_turn_memory_is_not_stored():
    sid = _sids()[0]
    a, _ = memory_store.save(sid, _m("short-lived-note", "You are trying a new notes layout.", horizon="14d"))
    b, _ = memory_store.save(sid, _m("stable-pref", "You like worked examples first."))
    assert horizon_of(a["id"]) == {"horizon": "14d", "expires_day": 24.0}
    assert horizon_of(b["id"]) == {"horizon": "long", "expires_day": None}
    row, why = memory_store.save(sid, _m("one-message", "You want this answer in bullets.", horizon="turn"))
    assert row is None and "this message" in why
    assert memory_store.save(sid, _m("bad-horizon", "You like short answers.", horizon="forever"))[0] is None


def test_an_expired_memory_is_not_recalled_even_before_tidy_runs():
    sid = _sids()[0]
    a, _ = memory_store.save(sid, _m("short-lived-note", "You are trying a new notes layout.", horizon="14d"))
    b, _ = memory_store.save(sid, _m("stable-pref", "You like worked examples first."))
    assert {r["id"] for r in memory_store.rows(sid)} == {a["id"], b["id"]}
    set_clock(sid, 24.0)  # its last day
    assert a["id"] in {r["id"] for r in memory_store.rows(sid)}
    set_clock(sid, 25.0)
    assert {r["id"] for r in memory_store.rows(sid)} == {b["id"]}
    assert not any("notes layout" in ln for ln in memory_store.index_lines(sid))
    bodies, _ = memory_store.bodies(sid, "notes layout", None)
    assert all(r["id"] != a["id"] for r in bodies)
    assert memory_store.tidy(sid)["expired"] == 1
    assert [r["status"] for r in memory_store.rows(sid, ("expired",))] == ["expired"]


def test_a_session_memory_lives_while_its_chat_is_open():
    sid = _sids()[0]
    t = threads.open_or_resume(sid)
    row, _ = memory_store.save(sid, _m("this-chat-only", "You are revising trees in this chat.", horizon="session"),
                               thread_id=t["id"])
    assert row["id"] in {r["id"] for r in memory_store.rows(sid)}
    threads.close(t["id"], "new_chat", write_note=False)
    assert row["id"] not in {r["id"] for r in memory_store.rows(sid)}
    assert memory_store.tidy(sid)["expired"] == 1


def test_flag_off_changes_nothing_about_memory(monkeypatch):
    monkeypatch.setenv("CONTINUITY_L", "0")
    sid = _sids()[0]
    row, _ = memory_store.save(sid, _m("plain-note", "You like worked examples first.", horizon="turn"))
    assert row is not None and "horizon" not in row  # the horizon is ignored, not enforced, and not stamped
    assert horizon_of(row["id"]) == {"horizon": None, "expires_day": None}
    with db.cursor() as cur:  # an old row past its day is still recalled until tidy, exactly as before
        cur.execute("UPDATE p1_memory SET expires_day=1 WHERE id=%s", (row["id"],))
    assert [r["id"] for r in memory_store.rows(sid)] == [row["id"]]


def test_flag_off_follow_ups_do_nothing_and_routes_are_404(client, monkeypatch):
    sid = _sids()[0]
    _, _, yes = convo(sid)
    monkeypatch.setenv("CONTINUITY_L", "0")
    assert continuity.create_followup(sid, "graph problems", 12.0, yes) == (None, "off")
    assert continuity.fire_due(sid) == []
    assert client.get(f"/api/students/{sid}/followups").status_code == 404
    assert client.get(f"/api/students/{sid}/weekly-arc").status_code == 404
    assert client.post("/api/admin/continuity/run", params={"student_id": sid}).status_code == 404


# ---------------- consented follow-ups ----------------

def test_a_follow_up_fires_on_its_day_with_consent_and_only_once():
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    f, why = continuity.create_followup(sid, "graph problems", 12.0, yes)
    assert why is None and f["status"] == "pending" and f["consent_turn_id"] == yes
    assert continuity.fire_due(sid) == []  # day 10: not due
    set_clock(sid, 12.0)
    made = continuity.fire_due(sid, tid)
    assert len(made) == 1 and "graph problems" in made[0]["text"]
    assert [n["moment"] for n in nudges.ready(sid)] == ["followup"]  # the student sees it
    assert continuity.fire_due(sid, tid) == []  # picked up once, never again
    assert continuity.get_followup(sid, f["id"])["status"] == "fired"


def test_a_follow_up_never_fires_without_consent_still_on_file():
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    f, _ = continuity.create_followup(sid, "graph problems", 12.0, yes)
    with db.cursor() as cur:  # the yes is gone (blanked, as Forget blanks a turn)
        cur.execute("UPDATE p1_turns SET redacted=true, text='[forgotten]' WHERE id=%s", (yes,))
    set_clock(sid, 12.0)
    assert continuity.fire_due(sid, tid) == []
    assert continuity.get_followup(sid, f["id"]) is None  # removed, not left to fire later
    assert nudges.ready(sid) == []
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_nudges WHERE student_id=%s", (sid,))
        assert cur.fetchone()["n"] == 0


def test_a_follow_up_is_refused_without_a_yes_to_an_offer():
    sid, other = _sids()[0], _sids()[1]
    set_clock(other, 10.0)
    _, _, no = convo(sid, yes="no thanks")
    assert continuity.create_followup(sid, "graph problems", 12.0, no)[0] is None
    _, _, hm = convo(sid, yes="what is a graph?")
    assert continuity.create_followup(sid, "graph problems", 12.0, hm)[0] is None
    _, _, nooffer = convo(sid, offer="Here is the answer.", yes="yes")  # the yes answered no question
    assert continuity.create_followup(sid, "graph problems", 12.0, nooffer)[0] is None
    assert continuity.create_followup(sid, "graph problems", 12.0, 99999999)[0] is None  # no such turn
    _, _, theirs = convo(other)
    assert continuity.create_followup(sid, "graph problems", 12.0, theirs)[0] is None  # someone else's yes
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_followups WHERE student_id=%s", (sid,))
        assert cur.fetchone()["n"] == 0


def test_a_follow_up_needs_a_stored_chat_so_off_the_record_makes_none():
    sid = _sids()[0]
    t = threads.open_or_resume(sid)
    with db.cursor() as cur:  # an off-the-record chat has no p1_turns rows at all; a made-up id fails the same way
        cur.execute("SELECT coalesce(max(id), 0) + 1000 AS n FROM p1_turns")
        ghost = cur.fetchone()["n"]
    assert continuity.create_followup(sid, "graph problems", 12.0, ghost) == (None, continuity.TEXT["refused_consent"])
    assert t["id"]


def test_a_health_topic_is_refused_and_so_is_a_bad_date():
    sid = _sids()[0]
    _, _, yes = convo(sid, offer="Want a check-in on how you are sleeping?")
    for topic in ("my sleep, only 4 hours", "skipping lunch", "my migraines"):
        assert continuity.create_followup(sid, topic, 12.0, yes)[0] is None
    assert continuity.create_followup(sid, "graph problems", 5.0, yes)[0] is None  # in the past
    assert continuity.create_followup(sid, "graph problems", 500.0, yes)[0] is None  # too far out
    assert continuity.create_followup(sid, "graph problems", 12.0, yes)[0] is not None


def test_the_student_can_cancel_and_a_cancelled_follow_up_stays_quiet(client):
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    r = client.post(f"/api/students/{sid}/followups", json={"topic": "graph problems", "due_in_days": 2,
                                                            "consent_turn_id": yes})
    assert r.status_code == 200, r.text
    fid = r.json()["id"]
    assert [x["id"] for x in client.get(f"/api/students/{sid}/followups").json()] == [fid]
    assert client.post(f"/api/students/{sid}/followups/{fid}/cancel").status_code == 200
    assert client.post(f"/api/students/{sid}/followups/{fid}/cancel").status_code == 404  # already cancelled
    set_clock(sid, 12.0)
    assert continuity.fire_due(sid, tid) == []
    assert client.post(f"/api/students/{sid}/followups", json={"topic": "x", "due_in_days": 2,
                                                              "consent_turn_id": 12345678}).status_code == 422


def test_paused_memory_holds_a_follow_up_back():
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    f, _ = continuity.create_followup(sid, "graph problems", 12.0, yes)
    set_clock(sid, 12.0)
    memory_store.set_paused(sid, True)
    assert continuity.fire_due(sid, tid) == []
    memory_store.set_paused(sid, False)
    assert len(continuity.fire_due(sid, tid)) == 1


def test_a_new_session_fires_a_due_follow_up_through_the_nudge_hook():
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    continuity.create_followup(sid, "graph problems", 12.0, yes)
    threads.close(tid, "new_chat", write_note=False)
    set_clock(sid, 12.0)
    t = threads.open_or_resume(sid)  # session start calls nudges.session_start
    assert [n["moment"] for n in nudges.ready(sid)] == ["followup"]
    assert t["id"] != tid


# ---------------- Forget, off the record, reset ----------------

def _live_copies(sid: str) -> dict:
    with db.cursor() as cur:
        cur.execute("SELECT (SELECT count(*) FROM p1_followups WHERE student_id=%s) AS followups, "
                    "(SELECT count(*) FROM p1_nudges WHERE student_id=%s AND moment='followup') AS nudges, "
                    "(SELECT count(*) FROM p1_weekly_arc WHERE student_id=%s) AS arcs", (sid, sid, sid))
        return dict(cur.fetchone())


def test_forgetting_the_memory_removes_its_follow_up_nudge_and_arc():
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    m, _ = memory_store.save(sid, _m("quokkavale-library", "You revise at the quokkavale library."))
    f, _ = continuity.create_followup(sid, "graph problems", 12.0, yes, memory_id=m["id"])
    set_clock(sid, 12.0)
    assert continuity.fire_due(sid, tid)
    continuity.rebuild_weekly(sid)
    assert _live_copies(sid) == {"followups": 1, "nudges": 1, "arcs": 1}
    assert forget.forget(sid, m["id"])
    assert _live_copies(sid) == {"followups": 0, "nudges": 0, "arcs": 0}


def test_forgetting_the_turn_the_yes_came_from_removes_the_follow_up():
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    m, _ = memory_store.save(sid, _m("zorbplan", "You plan to revise zorbplan topics."), turn_id=yes)
    with db.cursor() as cur:
        cur.execute("UPDATE p1_memory SET source_turn_id=%s WHERE id=%s", (yes, m["id"]))
    continuity.create_followup(sid, "graph problems", 12.0, yes)  # no memory link: only the yes ties it
    assert forget.forget(sid, m["id"])  # blanks the source turn, which is the yes
    assert _live_copies(sid)["followups"] == 0


def test_forget_everything_removes_every_follow_up_even_with_the_flag_now_off(monkeypatch):
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    memory_store.save(sid, _m("some-fact", "You like worked examples first."))
    continuity.create_followup(sid, "graph problems", 12.0, yes)
    set_clock(sid, 12.0)
    continuity.fire_due(sid, tid)
    continuity.create_followup(sid, "tree problems", 13.0, yes)
    continuity.rebuild_weekly(sid)
    monkeypatch.setenv("CONTINUITY_L", "0")  # removal is not behind the flag
    forget.forget_all(sid)
    assert _live_copies(sid) == {"followups": 0, "nudges": 0, "arcs": 0}


def test_reset_clears_follow_ups_and_arcs(client):
    sid = _sids()[0]
    tid, _, yes = convo(sid)
    continuity.create_followup(sid, "graph problems", 12.0, yes)
    memory_store.save(sid, _m("a-short-one", "You are trying a new layout.", horizon="14d"))
    continuity.rebuild_weekly(sid)
    assert client.post("/api/admin/reset").status_code == 200
    with db.cursor() as cur:
        for t in ("p1_followups", "p1_weekly_arc"):
            cur.execute(f"SELECT count(*) AS n FROM {t}")
            assert cur.fetchone()["n"] == 0
        cur.execute("SELECT count(*) AS n FROM p1_memory WHERE horizon IS NOT NULL")
        assert cur.fetchone()["n"] == 0


# ---------------- the weekly arc ----------------

def test_the_arc_summarises_the_week_and_leaves_out_forgotten_and_refused_items(client):
    sid = _sids()[0]
    set_clock(sid, 20.0)
    keep, _ = memory_store.save(sid, _m("evening-revision", "You revise best in the evening."))
    gone, _ = memory_store.save(sid, _m("cousin-wedding-jaipur", "Your cousin's wedding is in Jaipur."))
    with db.cursor() as cur:
        cur.execute("UPDATE p1_memory SET learned_day=19 WHERE student_id=%s", (sid,))
        for kind, t, data in (("answer_given", 19.2, '{"correct": true}'), ("answer_given", 19.4, '{"correct": false}'),
                              ("hint_given", 19.4, "{}"), ("answer_given", 3.0, '{"correct": true}')):
            cur.execute("INSERT INTO p1_events (student_id, t_days, kind, data) VALUES (%s,%s,%s,%s::jsonb)",
                        (sid, t, kind, data))
    arc = continuity.rebuild_weekly(sid)
    assert (arc["answers"], arc["answers_right"], arc["hints"]) == (2, 1, 1)
    assert {m["id"] for m in arc["new_memories"]} == {keep["id"], gone["id"]}
    assert forget.forget(sid, gone["id"])
    assert continuity.latest_arc(sid) is None  # Forget deletes the stored arc
    arc = continuity.rebuild_weekly(sid)
    assert [m["id"] for m in arc["new_memories"]] == [keep["id"]]
    assert "wedding" not in str(continuity.latest_arc(sid)).lower()
    r = client.get(f"/api/students/{sid}/weekly-arc")
    assert r.status_code == 200 and r.json()["answers"] == 2


def test_the_arc_rebuild_runs_as_a_job_and_through_the_admin_hook(client):
    sid = _sids()[0]
    assert jobs.enqueue("weekly_arc", sid)
    jobs.run_pending()
    assert continuity.latest_arc(sid) is not None
    r = client.post("/api/admin/continuity/run", params={"student_id": sid, "what": "arc"})
    assert r.status_code == 200 and r.json()["empty"] is True
    assert behaviour.KINDS  # the events the arc counts come from behaviour.py's table
