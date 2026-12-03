"""B-2a.7 on the Postgres test database: a turn's rows and writes (turn rows, card, memory, the memory's jobs) commit
together, and a failure part-way through a path D turn leaves none of them."""
from __future__ import annotations

import pytest

from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import DbLedger
from prototype.api.plux.stores import BaseStores
from prototype.api.tests.conftest import client  # noqa: F401  the base's database fixture, reused (no copy)

TABLES = ("p1_turns", "p1_proposals", "p1_memory", "p1_jobs")


class _Script:
    def __init__(self, *steps):
        self.steps = list(steps)

    def next(self, offered, messages=None):
        return self.steps.pop(0)


def _rows(sid):
    from prototype.api import db
    out = {}
    with db.cursor() as cur:
        for t in TABLES:
            col = "student_id" if t != "p1_jobs" else "key"
            cur.execute(f"SELECT count(*) AS n FROM {t} WHERE {col} = %s", (sid,))
            out[t] = cur.fetchone()["n"]
    return out


def _script(h, name):
    return _Script({"tool": "propose_change", "args": {"kind": "set_hours", "args": {
        "card": None, "minutes": None, "steps": None, "goal": None, "hours_per_week": h}, "why": "asked"}},
        {"tool": "remember", "args": {"type": "goals", "name": name, "description": "Exams start in March",
                                      "body": None}},
        {"text": "Here's the change, and I'll remember your exams."})


def _setup(i, monkeypatch):
    from prototype.api import db, proposals, vectors
    monkeypatch.setattr(vectors, "enabled", lambda: True)  # a saved memory queues its embed job (memory_store)
    st = BaseStores()
    sid = list(st.w.student_ids)[i % len(st.w.student_ids)]
    for c in proposals.open_for(st.w, sid):
        proposals.decline(st.w, sid, c["id"])
    with db.cursor() as cur:  # one pending job per (kind, key): clear it so a new one can be queued
        cur.execute("DELETE FROM p1_jobs WHERE key=%s AND status='pending'", (sid,))
    h = st.w.profile(sid).weekly_hours_available
    return st, sid, (6 if h != 6 else 7)


def test_a_good_turn_commits_its_rows_and_writes_together(client, monkeypatch):
    st, sid, h = _setup(111, monkeypatch)
    before = _rows(sid)
    out = run_turn(TurnIn(sid, f"make it {h} hours, and my exams start in March"), model=_script(h, "exams-march-ok"),
                   ledger=DbLedger(st), sleep=lambda s: None, stores=st)
    after = _rows(sid)
    assert not out.fallback_used and [w["kind"] for w in out.writes] == ["change", "memory"]
    assert after["p1_turns"] == before["p1_turns"] + 2
    assert after["p1_proposals"] == before["p1_proposals"] + 1
    assert after["p1_memory"] == before["p1_memory"] + 1
    assert after["p1_jobs"] == before["p1_jobs"] + 1  # the memory's embed job, in the same transaction


def test_a_failure_part_way_leaves_no_rows_or_jobs(client, monkeypatch):
    st, sid, h = _setup(112, monkeypatch)
    before = _rows(sid)
    real = DbLedger._one

    def flaky(self, w):  # fails after the turn rows, the card, the memory and its job were all written
        r = real(self, w)
        if w["kind"] == "memory":
            raise RuntimeError("injected: the last write fails")
        return r
    monkeypatch.setattr(DbLedger, "_one", flaky)
    out = run_turn(TurnIn(sid, f"make it {h} hours, and my exams start in March"), model=_script(h, "exams-march-x"),
                   ledger=DbLedger(st), sleep=lambda s: None, stores=st)
    assert out.fallback_used and out.writes == [] and out.shows == []
    assert _rows(sid) == before  # no turn row, no card, no memory, no job


def test_a_model_failure_keeps_the_exchange_and_drops_the_writes(client, monkeypatch):
    st, sid, h = _setup(113, monkeypatch)
    before = _rows(sid)

    class _ThenDown(_Script):
        def next(self, offered, messages=None):
            if self.steps:
                return self.steps.pop(0)
            raise TimeoutError("down")
    out = run_turn(TurnIn(sid, f"make it {h} hours"), model=_ThenDown({"tool": "propose_change", "args": {
        "kind": "set_hours", "args": {"card": None, "minutes": None, "steps": None, "goal": None,
                                      "hours_per_week": h}, "why": "asked"}}),
        ledger=DbLedger(st), sleep=lambda s: None, stores=st)
    after = _rows(sid)
    assert out.fallback_used and after["p1_proposals"] == before["p1_proposals"]
    assert after["p1_turns"] == before["p1_turns"] + 2


@pytest.mark.parametrize("table", TABLES)
def test_the_tables_exist(client, table):
    from prototype.api import db
    with db.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS t", (table,))
        assert cur.fetchone()["t"]
