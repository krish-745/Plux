"""B-2a.3 on the real stores (Postgres test database, engine World): a typed yes answers the student's open card,
and path B reads the engine. Skips when Postgres isn't running, like the base's own database tests."""
from __future__ import annotations

from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger
from prototype.api.plux.stores import BaseStores, DECLINED
from prototype.api.tests.conftest import client  # noqa: F401  the base's database fixture, reused (no copy)


class _Never:
    def next(self, *a, **k):
        raise AssertionError("path A makes no model call")


class _Down:
    def next(self, *a, **k):
        raise TimeoutError("down")


def _student(w, i):
    ids = list(w.student_ids)
    return ids[i % len(ids)]


def _card(w, sid, hours):
    from prototype.api import proposals
    out = proposals.create(w, sid, "set_hours", {"hours_per_week": hours}, origin="student_request",
                           reason=f"your weekly hours are now {hours:g}", request_text=f"set my hours to {hours:g}")
    assert out["status"] == "proposed"
    return out["id"]


def _turn(sid, text, model, st):
    return run_turn(TurnIn(sid, text), model=model, ledger=MemoryLedger(), sleep=lambda s: None, stores=st)


def test_typed_go_ahead_applies_the_open_card(client):  # behaviour a01's second message, through Plux
    st = BaseStores()
    sid = _student(st.w, 81)
    h = st.w.profile(sid).weekly_hours_available
    new = 5.0 if h != 5 else 6.0
    _card(st.w, sid, new)
    out = _turn(sid, "go ahead", _Never(), st)
    assert out.path == "A" and out.sentences[0].lower().startswith(f"done: your weekly hours are now {new:g}")
    assert st.w.profile(sid).weekly_hours_available == new


def test_typed_no_declines_the_open_card(client):  # behaviour a02
    st = BaseStores()
    sid = _student(st.w, 82)
    h = st.w.profile(sid).weekly_hours_available
    _card(st.w, sid, h + 2)
    out = _turn(sid, "no", _Never(), st)
    assert out.sentences == [DECLINED] and st.w.profile(sid).weekly_hours_available == h


def test_go_ahead_with_no_open_card_is_not_done(client):  # behaviour a03
    st = BaseStores()
    sid = _student(st.w, 83)
    from prototype.api import proposals
    for c in proposals.open_for(st.w, sid):
        proposals.decline(st.w, sid, c["id"])
    out = _turn(sid, "go ahead", _Down(), st)
    assert out.path == "D" and not out.sentences[0].lower().startswith(("done", "approved"))


def test_b_reads_the_engine_and_says_it_the_same_twice(client):
    st = BaseStores()
    sid = _student(st.w, 84)
    a, b = _turn(sid, "what should I do next", _Down(), st), _turn(sid, "what should I do next", _Down(), st)
    assert a.path == "B" and a.sentences == b.sentences
    assert a.sentences[0].startswith(("Next:", "You've done"))
