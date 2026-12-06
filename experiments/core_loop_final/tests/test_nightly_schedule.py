"""The nightly batch runs once per night after 03:00 India time, whoever triggers it, and only one at a time."""

from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta

from experiments.core_loop_final import nightly, scheduler
from experiments.core_loop_final.config import LoopConfig
from experiments.core_loop_final.store import MemoryStore

IST_3AM_IN_UTC = datetime(2026, 12, 7, 21, 30, tzinfo=UTC)  # 03:00 on 8 Dec in Asia/Kolkata


def test_night_starts_at_3am_india_time():
    assert nightly.night_start(IST_3AM_IN_UTC).isoformat() == "2026-12-08T03:00:00+05:30"
    assert nightly.night_start(IST_3AM_IN_UTC - timedelta(minutes=1)).isoformat() == "2026-12-07T03:00:00+05:30"


def test_runs_once_per_night():
    st = MemoryStore()
    first = nightly.run_if_due(st, IST_3AM_IN_UTC + timedelta(minutes=5))
    assert first["action"] == "ran" and first["refit_fsrs"]["action"] == "skipped"  # no reviews yet
    again = nightly.run_if_due(st, IST_3AM_IN_UTC + timedelta(hours=10))
    assert again["action"] == "skipped" and "already ran" in again["reason"]
    next_night = nightly.run_if_due(st, IST_3AM_IN_UTC + timedelta(days=1, minutes=1))
    assert next_night["action"] == "ran"
    assert [j["job"] for j in st.jobs].count(nightly.MARKER) == 2


def test_a_second_process_waits_for_the_first():
    st = MemoryStore()
    assert st.try_lock(nightly.LOCK)
    try:
        out = nightly.run_if_due(st, IST_3AM_IN_UTC + timedelta(minutes=5))
        assert out["action"] == "skipped" and "another process" in out["reason"]
    finally:
        st.unlock(nightly.LOCK)
    assert nightly.run_if_due(st, IST_3AM_IN_UTC + timedelta(minutes=6))["action"] == "ran"


def test_poke_starts_one_background_check_per_interval(monkeypatch):
    monkeypatch.setenv("CORE_LOOP_AUTO_NIGHTLY", "1")
    scheduler.reset()
    calls, done = [], threading.Event()

    def runner(cfg):
        calls.append(cfg)
        done.set()

    try:
        assert scheduler.poke(LoopConfig(), runner) is True
        assert done.wait(5)
        assert scheduler.poke(LoopConfig(), runner) is False  # checked moments ago
        assert len(calls) == 1
    finally:
        scheduler.reset()


def test_poke_is_off_when_disabled():
    scheduler.reset()
    assert scheduler.poke(LoopConfig(), lambda cfg: None) is False
