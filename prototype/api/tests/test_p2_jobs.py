"""Phase 3: prototype 2's nightly learning jobs run from the jobs table and learn from live answers only."""

from __future__ import annotations

import pytest

from prototype.api import db, jobs, kg_read

SID = "S026"


def _questions(n: int) -> list[str]:
    kg_read.preload() if kg_read._ROWS is None else None
    return sorted(q for q, r in kg_read._ROWS.items() if r["source"] == "derived")[:n]


def _answer(w, sid: str, topic: str, qids: list[str], pattern: str) -> None:
    graded = [{"item": {"id": f"quiz_{q}__{topic}", "activity": "quiz_item", "minutes": 5}, "correct": c == "R",
               "attempts": 1, "minutes": 1.0} for q, c in zip(qids, pattern)]
    w.submit_block(sid, topic, graded)


def _logged(sid: str) -> int:
    from prototype.api import mastery_p2

    return mastery_p2.bridge().conn.execute("SELECT count(*) FROM p2_answer_log WHERE student_id = %s",
                                            (sid,)).fetchone()[0]


def swap_back(w, old) -> None:
    """Put the session's p1 World back. A World installs belief V7 through a context manager; when a dropped World is
    garbage-collected that manager puts the baseline functions back for the whole process (no forgetting at all), so
    the p2 World is closed here, at a known moment, and V7 is installed again for the World that stays."""
    from experiments.prototype_1_3 import kt_variants as V
    from prototype.api import engine, mastery_p2

    w._stack.close()
    old._stack.enter_context(V.installed(V.VARIANTS[engine.BELIEF_VARIANT]))
    engine._world = old
    mastery_p2.reload()


@pytest.fixture()
def p2(client, monkeypatch):
    from prototype.api import engine, mastery_p2

    old = engine.world()
    monkeypatch.setenv("P1_BELIEF", "p2")
    engine._world, mastery_p2._bridge = None, None
    with db.cursor() as cur:
        assert cur.connection.info.dbname.startswith("funda_test"), cur.connection.info.dbname
    w = engine.world()
    w.reset()
    mastery_p2.bridge().conn.execute("DELETE FROM p2_student WHERE student_id LIKE %s", (SID + "%",))
    yield w
    monkeypatch.undo()
    swap_back(w, old)
    client.post("/api/admin/reset")


def test_live_answers_are_logged_once_and_replays_add_nothing(p2):
    w = p2
    topic = w.latest(SID)[1]["week"]["blocks"][0]["micro"]
    _answer(w, SID, topic, _questions(4), "RRWR")
    n = _logged(SID)
    assert n == 4
    w.store.replay(SID)
    assert _logged(SID) == n


def test_time_machine_copies_are_not_logged(p2):
    w = p2
    cid = w.copy(SID, "jobs")
    topic = w.latest(cid)[1]["week"]["blocks"][0]["micro"]
    _answer(w, cid, topic, _questions(3), "RRR")
    assert _logged(cid) == 0
    w.drop(cid)


def test_each_job_runs_from_the_queue_and_a_thin_fit_keeps_the_active_version(p2, client):
    from prototype.api import mastery_p2, p2_jobs

    w = p2
    topic = w.latest(SID)[1]["week"]["blocks"][0]["micro"]
    _answer(w, SID, topic, _questions(6), "RRWRRW")
    fsrs_before = mastery_p2.bridge().fsrs_version
    r = client.post("/api/admin/engine/relearn").json()
    assert sorted(r["queued"]) == sorted(p2_jobs.KINDS)
    jobs.run_pending(ignore_delay=True)
    assert set(p2_jobs.LAST) == set(p2_jobs.KINDS)
    for kind, out in p2_jobs.LAST.items():
        assert out.get("action"), (kind, out)
    status = client.get("/api/admin/engine").json()
    assert status["belief"] == "p2" and status["fsrs_version"] == fsrs_before  # six answers can't move FSRS
    assert status["item_version"] >= 1
