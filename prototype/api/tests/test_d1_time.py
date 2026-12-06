"""D1: the behaviour simulator and the time machine."""

from __future__ import annotations

import json
import re
import time

from prototype.api import db
from prototype.api.engine import world

SID = "S028"
CODE = re.compile(r"\bT\d+_[A-Z]|NO_TRIGGER|NO_EVIDENCE|PLAN_INVALID")


def _run(client, persona, days=10, seed=1, students=None):
    r = client.post("/api/admin/time/scenarios", json={"students": students or [SID], "persona": persona, "days": days, "seed": seed})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    t0 = time.time()
    while time.time() - t0 < 600:
        v = client.get(f"/api/admin/time/scenarios/{sid}").json()
        if v["state"] in ("done", "failed"):
            assert v["state"] == "done", v.get("error")
            return v
        time.sleep(0.5)
    raise AssertionError("scenario did not finish")


def _state(w, sid):
    return (len(w.store.events(sid)), w.latest(sid)[0], w.clock(sid), len(w.store.plan_history(sid)))


def _drop_all(client):
    for s in client.get("/api/admin/time/scenarios").json()["scenarios"]:
        client.delete(f"/api/admin/time/scenarios/{s['id']}")


def test_same_seed_same_run(client):
    client.post("/api/admin/reset")
    a = _run(client, "steady", 6, seed=7)
    b = _run(client, "steady", 6, seed=7)
    c = _run(client, "steady", 6, seed=8)
    sa, sb, sc = (x["per_student"][0]["series"] for x in (a, b, c))
    print("D1: series identical for the same seed:", sa == sb, "; differs for another seed:", sa != sc)
    assert sa == sb
    assert a["per_student"][0]["diff"]["plan_changes"] == b["per_student"][0]["diff"]["plan_changes"]
    assert sa != sc
    _drop_all(client)


def test_original_unchanged_and_copies_hidden(client):
    w = world()
    before = _state(w, SID)
    v = _run(client, "strong", 6)
    assert _state(w, SID) == before
    cid = v["per_student"][0]["copy"]
    assert "~" in cid and cid not in w.student_ids
    rows = client.get("/api/admin/attention").json()["rows"]
    assert all("~" not in r["student"] for r in rows)
    assert all("~" not in s for s in w.student_ids)
    assert w.store.events(cid)  # the copy did answer
    _drop_all(client)


def test_strong_beats_struggling(client):
    client.post("/api/admin/reset")  # own seed: the twins start from the seeded student, whatever ran before (T204)
    s = _run(client, "strong", 14)["per_student"][0]
    k = _run(client, "struggling", 14)["per_student"][0]
    print(f"D1: strong proven {s['diff']['proven_after']} (answers {s['answers']}), struggling {k['diff']['proven_after']} (answers {k['answers']})")
    # 14 days is too short for either twin to reach "proven" (3+ assessments, 0.85 Elo bar, D017), so compare
    # the mean belief at the end of the run instead (T204).
    assert s["series"]["mean_belief"][-1]["value"] > k["series"]["mean_belief"][-1]["value"]
    assert s["accuracy"] > k["accuracy"]
    _drop_all(client)


def test_no_engine_codes_and_shapes(client):
    v = _run(client, "away", 12)
    text = json.dumps(v)
    assert not CODE.search(text)
    r = v["per_student"][0]
    for k in ("proven_topics", "mean_belief", "plan_version", "minutes_planned", "minutes_done", "reviews_due", "accuracy", "answers"):
        arr = r["series"][k]
        assert len(arr) == 12 and set(arr[0]) == {"day", "value"}
    assert all(c["tag"] == "Simulated" and "count" in c and "of" in c for c in v["cohort"]["checks"])
    assert {c["id"] for c in v["cohort"]["checks"]} >= {"false_proven", "wheel_spin", "no_reason", "proven_planned_again", "over_hours", "guilt_words"}
    # the away persona does nothing from day 8 on (here: days 8-12)
    assert sum(p["value"] for p in r["series"]["answers"][7:]) == 0
    other = _run(client, "steady", 12)
    cmp = client.post("/api/admin/time/compare", json={"a": v["id"], "b": other["id"]})
    assert cmp.status_code == 200 and not CODE.search(cmp.text)
    assert cmp.json()["rows"][0]["student"] == SID
    _drop_all(client)


def test_delete_removes_every_copy_row(client):
    w = world()
    v = _run(client, "steady", 5)
    cid = v["per_student"][0]["copy"]

    def count():
        n = 0
        for t in ("students", "evidence_log", "student_skill_state", "plan_versions"):
            n += w.store.db.execute(f"SELECT count(*) FROM {t} WHERE student_id=?", (cid,)).fetchone()[0]
        with db.cursor() as cur:
            for t in ("p1_clock", "p1_events", "p1_sessions", "p1_explanations"):
                cur.execute(f"SELECT count(*) n FROM {t} WHERE student_id=%s", (cid,))
                n += cur.fetchone()["n"]
        return n

    assert count() > 0
    r = client.delete(f"/api/admin/time/scenarios/{v['id']}")
    assert r.status_code == 200 and r.json()["copies_removed"] == 1
    assert count() == 0
    assert client.get(f"/api/admin/time/scenarios/{v['id']}").status_code == 404


def test_behaviour_events_and_cap(client):
    v = _run(client, "struggling", 5)
    cid = v["per_student"][0]["copy"]
    from prototype.api import behaviour

    ev = behaviour.events(cid)
    assert {"session_started", "answer_given", "session_ended"} <= {e["kind"] for e in ev}
    ans = [e for e in ev if e["kind"] == "answer_given"]
    assert all({"seconds", "hints", "dont_know"} <= set(e["data"]) for e in ans)
    _drop_all(client)
    ids = [_run(client, "steady", 1, seed=i)["id"] for i in range(6)]
    kept = [s["id"] for s in client.get("/api/admin/time/scenarios").json()["scenarios"]]
    assert len(kept) == 5 and ids[0] not in kept
    _drop_all(client)


def test_run_presets(client):
    from prototype.api import timemachine

    for k in ("repeats", "hints_guesses"):
        r = timemachine.run_preset(k, SID)
        print("D1 preset", k, r)
        assert r["passed"] in (True, False) and "Simulated" in r["seen"]
    assert not any("~" in s["student"] for s in client.get("/api/admin/attention").json()["rows"])
