"""p1.1 C1: the console's read views (V1 to V7), onboarding as chosen, V4, V5, behaviour patterns, overview and feed.
Offline: no key, no model. Done-when (Part 8 H, row C1): V1 opens, two clicks to a journey, V3's twins differ and the weak
twin's card has an S1 sentence, every number has a count and a tag, no outbound call with no key."""

from __future__ import annotations

import json
import socket
from datetime import datetime, timezone

import pytest

from experiments.prototype_1_3.schemas import EvidenceEvent

from prototype.api import admin, db, patterns, reasons
from prototype.api.engine import world
from prototype.api.tests.test_onboarding import _finish, _run_check, _start

S1_SENTENCES = {t[2] for t in reasons.TRIGGERS.values()}


@pytest.fixture(scope="module")
def base(client):
    client.post("/api/admin/reset")
    return client


@pytest.fixture(scope="module")
def onboarded(base):
    """One student who joined through onboarding, answering the check right, with what was offered recorded."""
    o = base.get("/api/onboarding/options", params={"semester": 3, "goal_id": "GOAL_SDE"}).json()
    claim = next(s["code"] for s in o["subjects"] if s["checkable"] and s["semester"] and s["semester"] >= 3)
    d = _start(base, claims={claim: "comfortable"}, name="Asha")
    asked, _ = _run_check(base, d, "right")
    sid = _finish(base, d)["student_id"]
    steps = [i for i in base.get("/api/admin/feed", params={"limit": 200}).json()["items"] if i["kind"] == "onboarding"]
    return {"draft": d, "sid": sid, "asked": asked, "claim": claim, "feed_steps": steps}


def _no_outbound(monkeypatch):
    real = socket.socket.connect

    def guard(self, addr, *a, **k):
        host = addr[0] if isinstance(addr, tuple) else str(addr)
        if host not in ("127.0.0.1", "::1", "localhost", "0.0.0.0") and not str(host).startswith("/"):
            raise AssertionError(f"outbound connection to {host}")
        return real(self, addr, *a, **k)

    monkeypatch.setattr(socket.socket, "connect", guard)


# ---------------------------------------------------------------- V1, V2, V3, V6, V7 (what admin.py already had)

def test_v1_opens_and_every_number_has_a_count_and_tag(base, monkeypatch):
    _no_outbound(monkeypatch)
    r = base.get("/api/admin/attention")
    assert r.status_code == 200, r.text
    v = r.json()
    n = len(world().student_ids)
    assert v["title"] == "Who needs attention?" and v["line"]
    assert v["students"]["count"] == n and v["students"]["tag"]
    assert all(g["of"] == n and g["tag"] for g in v["groups"]), "each group says how many students it covers, with a tag"
    assert all(r["tag"] and r["reason"] and r["student"] for r in v["rows"])
    assert v["rows"] == sorted(v["rows"], key=lambda r: (r["rank"], r["student"])), "worst first"


def test_two_clicks_from_v1_to_a_journey(base):
    v = base.get("/api/admin/attention").json()
    sid = (v["rows"] or [{"student": base.get("/api/admin/students").json()["default"]}])[0]["student"]
    j = base.get(f"/api/admin/journey/{sid}")
    assert j.status_code == 200, j.text
    j = j.json()
    assert j["student"] == sid and j["tag"] and j["counts"]["of_students"] == 1
    assert j["timeline"] or j["empty"]
    assert base.get("/api/admin/journey/NOPE").status_code == 404


def test_v2_journey_has_changes_with_their_sentence_and_ff_leaves_the_original(base, monkeypatch):
    _no_outbound(monkeypatch)
    sid = "S026"
    before = base.get(f"/api/admin/journey/{sid}").json()
    ff = base.post(f"/api/admin/journey/{sid}/fast-forward")
    assert ff.status_code == 200, ff.text
    ff = ff.json()
    assert ff["copy_deleted"] and ff["answered"] > 0 and "~" not in json.dumps(ff)
    after = base.get(f"/api/admin/journey/{sid}").json()
    assert after["version"] == before["version"] and after["day"] == before["day"] and after["counts"] == before["counts"]
    assert "~" not in json.dumps(base.get("/api/admin/students").json())
    ch = [r for r in after["timeline"] if r["kind"] == "change"]
    assert ch and all(r["why"] in S1_SENTENCES for r in ch)


def test_ff_and_twins_work_on_a_student_who_already_has_answers(base):
    sid = "S026"
    base.post(f"/api/sim/{sid}/week", json={"quality": "mixed"})  # real answers and a second plan version
    v = base.get(f"/api/admin/journey/{sid}").json()
    assert v["counts"]["answers"] > 0
    ff = base.post(f"/api/admin/journey/{sid}/fast-forward")
    assert ff.status_code == 200, ff.text
    t = base.post("/api/admin/twins", params={"student": sid})
    assert t.status_code == 200, t.text
    assert base.get(f"/api/admin/journey/{sid}").json()["counts"] == v["counts"]


def test_v3_twins_differ_and_the_weak_card_has_an_s1_sentence(base, monkeypatch):
    _no_outbound(monkeypatch)
    t = base.post("/api/admin/twins").json()
    assert t["different"], t["line"]
    assert t["strong"]["answered"] > 0 and t["weak"]["answered"] > 0
    assert t["weak"]["change"], "the weak week should move the plan"
    assert t["weak"]["change"]["why"] in S1_SENTENCES
    assert t["weak"]["why"] and all(w in S1_SENTENCES for w in t["weak"]["why"])
    assert "~" not in json.dumps(t) and t["students"]["count"] == 1 and t["tag"]
    again = base.post("/api/admin/twins").json()
    assert again["weak"]["week"] == t["weak"]["week"], "a rerun gives the same copy, the same answers"


def test_copies_never_show_up_anywhere(base):
    w = world()
    sid = "S026"
    cid = admin._copy(w, sid, "t")
    try:
        with db.cursor() as cur:
            cur.execute("INSERT INTO p1_flag_events (student_id, question_id, kind, generated) VALUES (%s,'q_x','flag',true)", (cid,))
            cur.execute("INSERT INTO p1_change_feedback (student_id, version, verdict) VALUES (%s,2,'not_this')", (cid,))
            cur.execute("INSERT INTO p1_sessions (id, student_id, test_tag) VALUES ('sess-copy', %s, 'tester')", (cid,))
        for path in ("attention", "students", "overview", "patterns", "feed", "coverage", "onboarding", "edits", "situations"):
            body = base.get(f"/api/admin/{path}")
            assert body.status_code == 200, (path, body.text)
            assert "~" not in body.text, path
        assert cid not in w.student_ids
    finally:
        admin._drop(w, cid)
    with db.cursor() as cur:
        for t in ("p1_flag_events", "p1_change_feedback", "p1_sessions"):
            cur.execute(f"SELECT count(*) n FROM {t} WHERE student_id=%s", (cid,))
            assert cur.fetchone()["n"] == 0, t


def test_hidden_truth_is_cached_and_the_view_degrades_without_it(base, tmp_path, monkeypatch):
    w = world()
    sid = w.seed_ids[0]
    admin._TRUTH.clear()
    first = admin._hidden_truth(w, sid)
    monkeypatch.setattr(admin, "R", type("R", (), {"leaf_truth": staticmethod(lambda *a, **k: (_ for _ in ()).throw(AssertionError("re-read")))}))
    assert admin._hidden_truth(w, sid) is first, "read once per student"
    monkeypatch.undo()
    monkeypatch.setattr(admin, "HIDDEN", tmp_path / "absent")
    v = base.get("/api/admin/attention").json()
    g = next(g for g in v["groups"] if g["kind"] == "wrongly_proven")
    assert g["count"] == 0 and g["note"] == "needs hidden truth (dev only)" and g["available"] is False
    assert not [r for r in v["rows"] if r["kind"] == "wrongly_proven"]
    assert v["line"]
    assert base.get(f"/api/admin/journey/{sid}").status_code == 200


def test_v6_says_plainly_when_the_harness_is_not_there(base, tmp_path, monkeypatch):
    monkeypatch.setattr(admin, "EVALS_MAIN", tmp_path / "evals" / "__main__.py")
    r = base.post("/api/admin/checks/run")
    assert r.status_code == 200
    j = r.json()
    assert j["state"] == "unavailable" and "isn't in this install" in j["error"]
    c = base.get("/api/admin/checks").json()
    assert c["can_run"] is False and c["note"] and c["students"]["count"] and c["tag"]
    assert "Run all" in c["line"] or c["empty"] or c["rows"] is not None


def test_v7_situations_run_on_a_copy(base):
    s = base.get("/api/admin/situations").json()
    assert len(s["rows"]) == 10 and s["students"]["count"] == 1 and s["tag"]
    v0 = base.get("/api/admin/journey/S026").json()["version"]
    for key in ("strong_honest", "overclaimer", "admin_edit"):
        r = base.post(f"/api/admin/situations/{key}/run", params={"student": "S026"})
        assert r.status_code == 200, r.text
        assert r.json()["result"] in ("pass", "fail", "not_checked") and r.json()["seen"]
    assert base.post("/api/admin/situations/low_cgpa/run").json()["result"] == "needs_simulator"
    assert base.post("/api/admin/situations/nope/run").status_code == 404
    assert base.get("/api/admin/journey/S026").json()["version"] == v0


# ---------------------------------------------------------------- onboarding as chosen (V2) and V4

def test_journey_shows_each_question_with_its_options_and_the_pick(base, onboarded):
    j = base.get(f"/api/admin/journey/{onboarded['sid']}").json()
    steps = {s["step"]: s for s in j["onboarding"]}
    assert [s["step"] for s in j["onboarding"]][:4] == ["consent", "who", "background", "goals"], "in order"
    g = steps["goals"]
    assert g["options_recorded"] and g["at"]
    assert any(o["id"] == "GOAL_SDE" for grp in g["offered"] for o in grp["options"])
    assert "Software" in g["value"] or g["value"]
    assert steps["who"]["typed"] and "Asha" not in json.dumps(j), "a name stays out of the journey"
    c = j["onboarding_check"]
    assert len(c) == len(onboarded["asked"])
    assert all(a["options_recorded"] and a["picked"] is not None and a["at"] for a in c)
    assert any(a["options"] for a in c) or all(a["options"] is None for a in c)
    assert j["onboarding_meta"]["finished"]


def test_old_onboarding_rows_say_options_not_recorded(base, onboarded):
    with db.cursor() as cur:
        cur.execute("SELECT facts FROM p1_onboarding WHERE student_id=%s", (onboarded["sid"],))
        facts = cur.fetchone()["facts"]
        for v in facts.values():
            v.pop("offered", None)
            v.pop("at", None)
        from psycopg.types.json import Jsonb

        cur.execute("UPDATE p1_onboarding SET facts=%s WHERE student_id=%s", (Jsonb(facts), onboarded["sid"]))
    j = base.get(f"/api/admin/journey/{onboarded['sid']}").json()
    assert j["onboarding"] and all(s["options_recorded"] is False and s["offered"] is None and s["at"] is None for s in j["onboarding"])


def test_seed_students_show_the_seed_profile(base):
    j = base.get("/api/admin/journey/S026").json()
    assert j["onboarding"][0]["value"] == "Seed profile" and j["onboarding_check"] == []


def test_v4_funnel(base, onboarded):
    v = base.get("/api/admin/onboarding").json()
    assert v["students"]["count"] >= 1 and v["tag"] and v["line"]
    steps = [f["step"] for f in v["funnel"]]
    assert steps == ["consent", "who", "background", "goals", "sharpen", "claims", "check", "time", "voice", "finish"]
    assert all(f["of"] == v["students"]["count"] for f in v["funnel"])
    fin = next(f for f in v["funnel"] if f["step"] == "finish")
    assert fin["reached"] >= 1
    chk = next(f for f in v["funnel"] if f["step"] == "check")
    assert chk["seconds_count"] >= 1 and chk["median_seconds"] is not None
    sv = next(r for r in v["said_vs_tested"] if r["area"] == onboarded["claim"])
    assert sv["said"] >= 1 and sv["asked"] >= 1 and sv["right_share"] is not None


# ---------------------------------------------------------------- V5

def test_v5_grid_and_csv(base):
    v = base.get("/api/admin/coverage").json()
    n = len(world().student_ids)
    assert v["students"]["count"] == n and v["tag"] and v["line"]
    assert sum(r["students"] for r in v["rows"]) == n
    for r in v["rows"]:
        assert sum(r["topics_by_questions"].values()) == r["topics"]
        assert set(r["topics_by_questions"]) == {"0", "1", "2", "3+"} and r["plans_made"] <= r["students"]
    assert any(not r["has_map"] and r["students"] for r in v["rows"]) or v["students"]["on_unmapped_goals"] == 0
    csv = base.get("/api/admin/coverage.csv")
    assert csv.status_code == 200 and csv.headers["content-type"].startswith("text/csv")
    lines = csv.text.strip().splitlines()
    assert lines[0] == "goal_id,goal,topic_id,topic,questions,students_on_goal"
    assert len(lines) - 1 == v["gaps"]["count"]


# ---------------------------------------------------------------- behaviour patterns

def _ev(day, ok=True, i=1, topic="t1"):
    return EvidenceEvent(event_id=i, student_id="X", node_id=topic, item_id=f"quiz_q{i}__{topic}", signal_type="diagnostic_quiz",
                         raw_score=100.0 if ok else 0.0, timestamp_days=day)


def _beh(kind="answer_given", t=0.0, session=None, hour=10, **data):
    return {"kind": kind, "t_days": t, "session_id": session, "data": data,
            "created_at": datetime(2026, 11, 1, hour, tzinfo=timezone.utc)}


def test_pattern_labels_follow_their_rules():
    m = patterns.metrics([], [], 0.0)
    assert m["pattern"]["label"] == "No answers yet" and m["median_seconds"] is None and m["hint_rate"] == {"value": None, "count": 0}
    away = patterns.metrics([_ev(1, i=k) for k in range(1, 7)], [], 20.0)
    assert away["pattern"]["label"] == "Away" and away["days_away"] == 19.0
    evs = [_ev(1 + k % 3, ok=False, i=k) for k in range(1, 7)]
    guess = patterns.metrics(evs, [_beh(item=f"quiz_q{k}__t1", correct=False, seconds=3, hints=0, session="s") for k in range(1, 7)], 5.0)
    assert guess["pattern"]["label"] == "Fast wrong answers (guessing)" and guess["fast_wrong"] == 6 and guess["median_seconds"] == 3.0
    hints = patterns.metrics(evs, [_beh(item=f"quiz_q{k}__t1", correct=True, seconds=40, hints=2) for k in range(1, 7)], 5.0)
    assert hints["pattern"]["label"] == "Leans on hints" and hints["hint_rate"] == {"value": 1.0, "count": 6}
    cram = patterns.metrics([_ev(0, i=k) for k in range(1, 9)] + [_ev(9, i=k) for k in range(9, 17)] + [_ev(14, i=20)], [], 15.0)
    assert cram["pattern"]["label"] == "Crams before a gap"
    steady = patterns.metrics([_ev(d, i=d + 1) for d in range(0, 16, 2)], [], 16.0)
    assert steady["pattern"]["label"] == "Steady" and steady["active_weeks"] >= 2
    few = patterns.metrics([_ev(1, i=1), _ev(2, i=2)], [], 3.0)
    assert few["pattern"]["label"] == "Too few answers" and few["pattern"]["rule"]


def test_pattern_series_and_numbers():
    evs = [_ev(0, True, 1), _ev(0, False, 2, "t2"), _ev(1, True, 3), _ev(1, True, 4), _ev(1, True, 5)]
    beh = [_beh("session_started", 0.0, "a"), _beh("session_started", 1.0, "b"),
           _beh(item="quiz_q1__t1", correct=True, seconds=10, hints=0, dont_know=False, session="a", hour=9),
           _beh(item="quiz_q2__t2", correct=False, seconds=30, hints=1, dont_know=True, session="a", hour=9),
           _beh(item="quiz_q3__t1", correct=True, seconds=20, hints=0, session="b", hour=21)]
    m = patterns.metrics(evs, beh, 2.0)
    assert m["accuracy_by_day"] == [{"day": 0, "value": 0.5, "count": 2}, {"day": 1, "value": 1.0, "count": 3}]
    assert m["answers_by_day"] == [{"day": 0, "value": 2}, {"day": 1, "value": 3}]
    assert m["longest_run"] == 3 and m["median_seconds"] == 20.0 and m["seconds_count"] == 3
    assert m["hint_rate"] == {"value": 0.333, "count": 3} and m["dont_know_rate"] == {"value": 0.333, "count": 3}
    assert m["sessions_per_week"]["basis"] == "sessions" and m["sessions_per_week"]["series"] == [{"day": 0, "value": 2}]
    hours = {h["hour"]: h["value"] for h in m["hours"]}
    assert hours[9] == 2 and hours[21] == 1 and len(m["hours"]) == 24
    assert m["topics_switched_per_session"]["value"] == 0.5 and m["topics_switched_per_session"]["count"] == 2


def test_pattern_endpoints(base, onboarded):
    v = base.get("/api/admin/patterns")
    assert v.status_code == 200, v.text
    v = v.json()
    n = len(world().student_ids)
    assert v["students"]["count"] == n and len(v["rows"]) == n and v["tag"]
    assert sum(x["count"] for x in v["labels"]) == n and all(x["of"] == n and x["rule"] for x in v["labels"])
    assert all(r["pattern"] and r["rule"] and r["why"] for r in v["rows"])
    one = base.get("/api/admin/patterns/S026").json()
    assert one["pattern"]["label"] and one["metrics"]["accuracy_by_day"] is not None
    assert one["students"]["count"] == 1 and one["tag"] == "Simulated"
    assert base.get("/api/admin/patterns/NOPE").status_code == 404
    o = base.get(f"/api/admin/patterns/{onboarded['sid']}").json()
    assert o["tag"] == "Onboarded"


# ---------------------------------------------------------------- overview and feed

def test_overview_kpis_have_counts_tags_and_series(base, monkeypatch):
    _no_outbound(monkeypatch)
    base.post("/api/sim/S013/week", json={"quality": "weak"})
    v = base.get("/api/admin/overview").json()
    assert {k["key"] for k in v["kpis"]} == {"active", "answers", "proofs", "plan_changes", "flags", "not_this"}
    for k in v["kpis"]:
        assert k["tag"] and isinstance(k["students"], int) and isinstance(k["value"], int) and k["tip"]
        assert all(set(p) >= {"day", "value"} for p in k["series"])
        assert sum(p["value"] for p in k["series"]) == k["value"] or k["key"] == "active"
    ans = next(k for k in v["kpis"] if k["key"] == "answers")
    assert ans["value"] > 0 and v["students"]["count"] == len(world().student_ids)


def test_feed_is_incremental_and_has_every_kind(base):
    first = base.get("/api/admin/feed").json()
    assert first["items"] and first["cursor"] >= first["items"][0]["seq"]
    seqs = [i["seq"] for i in first["items"]]
    assert seqs == sorted(seqs, reverse=True)
    idle = base.get("/api/admin/feed", params={"after": first["cursor"]}).json()
    assert idle["items"] == [] and idle["cursor"] == first["cursor"]
    base.post("/api/sim/S028/week", json={"quality": "weak"})
    sid = "S028"
    v = base.get(f"/api/admin/journey/{sid}").json()
    ver = max(r["version"] for r in v["timeline"] if r["kind"] == "change")
    assert base.post(f"/api/students/{sid}/changes/{ver}/feedback", json={"verdict": "not_this"}).status_code == 200
    new = base.get("/api/admin/feed", params={"after": first["cursor"], "limit": 200}).json()
    kinds = {i["kind"] for i in new["items"]}
    assert {"answer", "plan", "tap"} <= kinds, kinds
    plan = next(i for i in new["items"] if i["kind"] == "plan")
    assert any(s in plan["text"] for s in S1_SENTENCES), "a plan change carries its sentence"
    assert "T7_" not in json.dumps(new) and "NO_TRIGGER" not in json.dumps(new)


def test_feed_has_each_onboarding_step(onboarded):
    steps = {i["step"] for i in onboarded["feed_steps"]}
    assert {"consent", "goals", "claims", "time", "voice", "finish"} <= steps, steps
    assert all("Asha" not in i["text"] for i in onboarded["feed_steps"])


def test_idle_polls_stay_cheap_after_a_lot_has_happened(base):
    import time

    for sid in world().seed_ids[3:15]:
        base.post(f"/api/sim/{sid}/week", json={"quality": "mixed"})
        base.post(f"/api/sim/{sid}/week", json={"quality": "weak"})
    cur = base.get("/api/admin/feed", params={"limit": 200}).json()["cursor"]
    base.get("/api/admin/overview")
    t = {}
    for name, path, params in (("feed", "/api/admin/feed", {"after": cur}), ("overview", "/api/admin/overview", {}),
                               ("patterns", "/api/admin/patterns", {}), ("attention", "/api/admin/attention", {})):
        t0 = time.perf_counter()
        for _ in range(3):
            assert base.get(path, params=params).status_code == 200
        t[name] = round((time.perf_counter() - t0) / 3, 3)
    print("IDLE POLL SECONDS", t)
    assert t["feed"] < 1.0 and t["overview"] < 2.0, t


def test_one_definition_of_a_mapped_goal(base):
    mapped = {g["id"]: g["mapped"] for g in base.get("/api/goals").json()}
    cov = {r["goal"]: r["has_map"] for r in base.get("/api/admin/coverage").json()["rows"]}
    lab = {g["id"]: g["has_topic_map"] for g in base.get("/api/admin/lab/goals").json()}
    assert mapped == cov == lab
