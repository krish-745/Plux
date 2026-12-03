"""B-2a.4 on the real stores (Postgres test database): propose_change dry-runs on the engine and the card is made only
when the ledger commits; remember, recall and forget go through memory_store; behaviour a01 runs end to end."""
from __future__ import annotations

from prototype.api.plux import tools
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import DbLedger
from prototype.api.plux.stores import BaseStores
from prototype.api.tests.conftest import client  # noqa: F401  the base's database fixture, reused (no copy)


class _Script:
    def __init__(self, *steps):
        self.steps = list(steps)

    def next(self, offered, messages=None):
        return self.steps.pop(0)


def _sid(st, i):
    ids = list(st.w.student_ids)
    return ids[i % len(ids)]


def _clear_cards(st, sid):
    from prototype.api import proposals
    for c in proposals.open_for(st.w, sid):
        proposals.decline(st.w, sid, c["id"])


def _hours(h):
    return {"kind": "set_hours", "args": {"card": None, "minutes": None, "steps": None, "goal": None,
                                          "hours_per_week": h}, "why": "student asked"}


def _turn(st, sid, text, model):
    return run_turn(TurnIn(sid, text), model=model, ledger=DbLedger(st), sleep=lambda s: None, stores=st)


def test_a01_five_hours_then_go_ahead(client):
    st = BaseStores()
    sid = _sid(st, 91)
    _clear_cards(st, sid)
    h = st.w.profile(sid).weekly_hours_available
    new = 5 if h != 5 else 6
    one = _turn(st, sid, f"i can only give {new} hours a week now",
                _Script({"tool": "propose_change", "args": _hours(new)}, {"text": "Here's that change for you."}))
    assert one.path == "D" and [s["kind"] for s in one.shows] == ["change"]
    assert st.w.profile(sid).weekly_hours_available == h  # nothing moved before the student says yes
    two = _turn(st, sid, "go ahead", None)
    assert two.path == "A" and two.sentences[0].lower().startswith(f"done: your weekly hours are now {new}")
    assert st.w.profile(sid).weekly_hours_available == new


def test_a_failed_turn_makes_no_card(client):
    st = BaseStores()
    sid = _sid(st, 92)
    _clear_cards(st, sid)

    class _ThenDown(_Script):
        def next(self, offered, messages=None):
            if self.steps:
                return self.steps.pop(0)
            raise TimeoutError("down")
    out = _turn(st, sid, "make it 7 hours", _ThenDown({"tool": "propose_change", "args": _hours(7)}))
    from prototype.api import proposals
    assert out.fallback_used and out.writes == [] and proposals.open_for(st.w, sid) == []


def test_a_04h_only_kind_is_unsupported_on_the_base(client):
    st = BaseStores()
    c = tools.Ctx(_sid(st, 94), "main", False, {}, [], stores=st, text="x")
    args = {"kind": "defer", "args": {"card": None, "minutes": None, "steps": None, "goal": None,
                                      "hours_per_week": None}, "why": "later"}
    assert tools.run("propose_change", args, c)["error"] == "unsupported"


def test_remember_recall_forget_go_through_memory_store(client):
    from prototype.api import memory_store
    st = BaseStores()
    sid = _sid(st, 95)
    name = "exams-in-march-t150"
    rem = {"type": "goals", "name": name, "description": "My exams start in March", "body": None}
    _turn(st, sid, "remember my exams start in March",
          _Script({"tool": "remember", "args": rem}, {"text": "Noted."}))
    rows = [r for r in memory_store.rows(sid) if r["name"] == name]
    assert rows, "the memory was saved through memory_store"
    got = tools.run("recall", {"ids": [rows[0]["id"]], "query": None},
                    tools.Ctx(sid, "main", False, {}, st.memories(sid), stores=st))
    assert got["memories"] and got["memories"][0]["name"] == name
    _turn(st, sid, "forget that", _Script({"tool": "forget", "args": {"id": rows[0]["id"]}}, {"text": "Gone."}))
    assert not [r for r in memory_store.rows(sid) if r["name"] == name]


# -- B-2a.5 on the base ------------------------------------------------------------------------------------------
def _profile_args(**k):
    return {"goal": None, "programme": None, "semesters_done": None, "hours_per_week": None, **k}


def test_update_profile_reads_the_record_back_and_changes_nothing(client):
    st = BaseStores()
    sid = _sid(st, 101)
    on = st.on_file(sid)
    c = tools.Ctx(sid, "main", False, {}, [], stores=st, text="x")
    r = tools.run("update_profile", _profile_args(semesters_done=(on["semesters_done"] + 2) % 8), c)
    assert r["record_says"] == {"semesters_done": on["semesters_done"]} and c.staged == []
    assert st.on_file(sid) == on


def test_update_profile_hours_become_a_card_not_a_change(client):
    st = BaseStores()
    sid = _sid(st, 102)
    on = st.on_file(sid)
    new = 6 if on["hours_per_week"] != 6 else 7
    c = tools.Ctx(sid, "main", False, {}, [], stores=st, text=f"I have {new} hours")
    r = tools.run("update_profile", _profile_args(hours_per_week=new), c)
    assert r["cards"] == ["set_hours"] and c.staged[-1]["change"] == "set_hours"
    assert st.on_file(sid)["hours_per_week"] == on["hours_per_week"]


def test_update_profile_refuses_impossible_hours_with_the_best_valid_option(client):
    st = BaseStores()
    c = tools.Ctx(_sid(st, 103), "main", False, {}, [], stores=st, text="x")
    r = tools.run("update_profile", _profile_args(hours_per_week=55), c)
    assert r["blocked"]["hours_per_week"]["nearest"] == 40 and c.staged == []


def test_start_check_shows_a_stored_question_and_ends_the_turn(client):
    from prototype.api import views
    from prototype.api.plux.agent import CHECK_LINE
    st = BaseStores()
    sid = _sid(st, 104)
    topic = views.week(st.w, sid)["blocks"][0]["topic"]
    out = _turn(st, sid, "test me on this", _Script({"tool": "start_check", "args": {"kind": "prove_it", "card": topic}},
                                                     {"text": "should never be said"}))
    assert " ".join(out.sentences) == CHECK_LINE and out.shows[-1]["kind"] == "check"
    assert out.shows[-1]["data"]["question"]["question_id"]


def test_start_check_refuses_a_topic_outside_this_week(client):
    st = BaseStores()
    sid = _sid(st, 105)
    c = tools.Ctx(sid, "main", False, {}, [], stores=st, text="x")
    other = next(t for t in st.w.kg.micro if t not in {b["topic"] for b in __import__(
        "prototype.api.views", fromlist=["week"]).week(st.w, sid)["blocks"]})
    r = tools.run("start_check", {"kind": "review", "card": other}, c)
    assert r["error"] == "blocked" and r["detail"]["nearest"]


def test_start_modality_runs_the_mock_and_refuses_the_rest(client):
    st = BaseStores()
    c = tools.Ctx(_sid(st, 106), "main", False, {}, [], stores=st, text="x")
    assert tools.run("start_modality", {"kind": "M4", "card": None}, c)["shown"] is True
    assert c.shows[-1]["kind"] == "mock"
    assert tools.run("start_modality", {"kind": "M5", "card": None}, c)["error"] == "unsupported"
