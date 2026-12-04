"""Side questions on a practice page (2026-11-30): "whats the question" got "I have no notes on that" because every turn
there is an aside, an aside answers only from notes, and the question's own notes were floored away. Now a read-back is
answered in code from what the browser already shows, and a content ask falls back to the question's own notes."""

from __future__ import annotations

import pytest

from prototype.api import kg_read, retrieval_port
from prototype.api import professor as P

ITEM = {"item_id": "it1", "question_id": "q1", "format": "mcq",
        "text": "A loop reads the same counter variable on every iteration. Which kinds of locality does this show?",
        "stem": None, "options": ["Temporal for the counter, spatial for the array.", "Spatial for both."],
        "difficulty": 2, "source": "derived", "gradable": True, "sources": []}
ANSWER = "A. Temporal for the counter, spatial for the array."
PAGE = {"screen": "practise", "topic": "memory_hierarchy", "item_id": "it1", "step": {"n": 1, "of": 3}}
NOTE = {"id": "n1", "text": "Temporal locality: the same data is used again soon.", "note_id": "n1", "graph": "cs",
        "pages": [703], "rank": 1.0, "sources": []}


class _World:
    def profile(self, sid):
        return None


@pytest.fixture
def stubs(monkeypatch):
    calls = {"passages": 0, "item_passages": 0}

    def passages(*a, **k):
        calls["passages"] += 1
        return []

    def item_passages(*a, **k):
        calls["item_passages"] += 1
        return [NOTE]

    monkeypatch.setattr(kg_read, "item_public", lambda item_id: ITEM if item_id == "it1" else None)
    monkeypatch.setattr(kg_read, "item_reveal", lambda item_id: {"answer": ANSWER, "solution": None, "sources": []})
    monkeypatch.setattr(retrieval_port, "passages", passages)
    monkeypatch.setattr(retrieval_port, "item_passages", item_passages)
    monkeypatch.setattr(retrieval_port, "item_notes", lambda item_id: ["n1"] if item_id else [])
    monkeypatch.setattr(P, "get_llm", lambda: None)
    return calls


def _turn(text: str, page: dict | None = PAGE) -> P.Turn:
    pg = dict(page or {})
    return P.Turn(sid="S026", session="s", text=text, screen=pg.get("screen"), topic=pg.get("topic"),
                  item_id=pg.get("item_id"), mode="aside", page=pg)


@pytest.mark.parametrize("text", ["whats the question", "What's the question?", "read the question again",
                                  "what are the options", "repeat it", "which question am I on",
                                  "can you read it out"])
def test_a_read_back_returns_the_question_from_code(stubs, text):
    r = P.aside(_World(), _turn(text))
    assert r["intent"] == "read_question"
    assert r["source"] == "rules"
    assert "Which kinds of locality" in r["text"]
    assert "Spatial for both." in r["text"] and "Question 1 of 3" in r["text"]
    assert stubs["passages"] == 0 and stubs["item_passages"] == 0  # no search, no model


def test_a_read_back_keeps_the_way_back(stubs):
    r = P.aside(_World(), _turn("whats the question"))
    assert r["resume"]["label"] == "Back to question 1 of 3"


def test_a_read_back_never_says_which_option_is_right(stubs):
    text = P.aside(_World(), _turn("whats the question"))["text"].lower()
    assert "answer" not in text and "correct" not in text and "right" not in text


@pytest.mark.parametrize("text", ["what is the question about caching and why do loops matter here",
                                  "what is spatial locality"])
def test_a_content_ask_is_not_a_read_back(stubs, text):
    assert P.aside(_World(), _turn(text))["intent"] == "side_question"


def test_a_content_ask_falls_back_to_the_questions_own_notes(stubs):
    r = P.aside(_World(), _turn("explain this one more simply"))
    assert stubs["item_passages"] == 1
    assert not r["detail"]["declined"] and r["detail"]["fallback"] == "item_notes"
    assert r["cites"] == ["n1"]


def test_with_no_question_open_and_no_passages_it_still_declines(stubs):
    r = P.aside(_World(), _turn("whats the question", page={"screen": "today"}))
    assert r["detail"]["declined"] is True
    assert stubs["item_passages"] == 0


def test_the_model_sees_the_question_but_never_the_answer(stubs):
    q = P.aside_question("it1")
    assert q["text"].startswith("A loop") and q["options"] == ITEM["options"]
    assert "answer" not in q and ANSWER not in str(q)


# ---- board threads (2026-11-30, second log): every turn in a practice block is an aside, and asides never routed, so
# "Did you change any plan?" said after the block got "I have no notes on that". Unasked asides now route first.

BOARD = {"screen": "practise", "topic": "memory_hierarchy"}


def _drain(gen):
    events = []
    try:
        while True:
            events.append(next(gen))
    except StopIteration as stop:
        return stop.value, events


@pytest.fixture
def board(stubs, monkeypatch):
    seen = {"handled": [], "aside": 0}

    def handle(w, t):
        seen["handled"].append(t.intent)
        return P.reply("words", f"handled {t.intent}", intent=t.intent)

    real_aside = P.aside

    def aside(w, t):
        seen["aside"] += 1
        return real_aside(w, t)

    monkeypatch.setattr(P, "handle", handle)
    monkeypatch.setattr(P, "aside", aside)
    monkeypatch.setattr(P, "recent_turns", lambda sid, n=6: [])
    monkeypatch.setattr(P.retrieve, "fact_answer", lambda student, text: None)
    return seen


def _board_turn(text: str, modality: str = "text") -> P.Turn:
    t = _turn(text, page=BOARD)
    t.modality = modality
    t.thread = {"id": "th1", "kind": "board", "student_id": "S026"}
    return t


def test_a_plan_question_in_a_board_gets_the_plan_answer(board):
    r, _ = _drain(P.aside_events(_World(), _board_turn("did you change my plan?"), asked=False))
    assert r["intent"] in ("why_changed", "show_plan") and board["aside"] == 0
    assert r["resume"]["label"].startswith("Back to")


def test_chatter_in_a_board_is_never_the_notes_decline(board):
    r, _ = _drain(P.aside_events(_World(), _board_turn("We are back to question 4.", "speech"), asked=False))
    assert r["intent"] in ("unclear", "smalltalk")
    assert not (r.get("detail") or {}).get("declined")


def test_a_lecture_question_in_a_board_is_still_a_notes_aside(board):
    r, _ = _drain(P.aside_events(_World(), _board_turn("what is spatial locality"), asked=False))
    assert board["aside"] == 1 and r["intent"] == "side_question"


def test_an_explicit_btw_is_not_routed(board):
    r, _ = _drain(P.aside_events(_World(), _board_turn("did you change my plan?"), asked=True))
    assert board["aside"] == 1 and board["handled"] == []


def test_a_change_asked_in_a_board_is_offered_not_run(board):
    r, _ = _drain(P.aside_events(_World(), _board_turn("set my hours to 10 a week"), asked=False))
    assert board["handled"] == [] and board["aside"] == 0
    assert r["intent"] == "plan_request" and any(a.get("target") == "today" for a in r["actions"])


# ---- answers from records (2026-11-30, context layers): an aside answers from notes OR from the student's plan and
# what is on screen, and declines only when neither covers it. A records answer passes the same sentence check as a
# main reply (no invented numbers, codes or topics; no leak).

class _Res:
    ok, error_kind, thinking, effort = True, None, None, None


class _Door:
    """A stand-in model door for aside(): returns `got` as the parsed answer and keeps what it was sent."""

    class ds:
        llm_fake = False

    def __init__(self, got):
        self.got, self.sent, self.fallbacks = got, [], []

    def messages(self, kind, msgs, *, schema=None, name=None, model=None):
        self.sent.append((kind, schema))
        return _Res(), self.got

    def note_fallback(self, kind, why):
        self.fallbacks.append((kind, why))


PLAN = {"plan_version": 2, "this_week_topics": ["memory_hierarchy", "caches"], "readiness": {"proven": 1, "topics": 9}}
FOCUS = {"topic": "memory_hierarchy", "state": "practising", "for_goal": True, "checks": 3, "checks_needed": 5,
         "this_block": ["Question 1: right on the first try", "Question 2: not right on the first try"]}


@pytest.fixture
def records(stubs, monkeypatch):
    seen = {}

    def assemble(w, thread, **kw):
        seen.update(kw)
        return [{"role": "user", "content": "x"}], {"sections": {}, "tokens": 1, "level": 0}

    monkeypatch.setattr(P.context, "assemble", assemble)
    monkeypatch.setattr(P.context, "plan_of", lambda w, sid: PLAN)
    monkeypatch.setattr(P.context, "focus_of", lambda w, sid, page, thread=None: FOCUS)
    monkeypatch.setattr(P.page, "for_model", lambda w, sid, pg: {})
    from prototype.api import memory_store

    monkeypatch.setattr(memory_store, "bodies", lambda sid, text, intent, qvec=None: (
        [{"id": 1, "type": "preference", "body": "short answers", "description": "short"}], "fts"))
    return seen


def _with(monkeypatch, got) -> _Door:
    door = _Door(got)
    monkeypatch.setattr(P, "get_llm", lambda: door)
    return door


def _item_turn(text):
    t = _turn(text)
    t.thread = {"id": "th1", "kind": "board", "student_id": "S026"}
    return t


def test_a_progress_question_with_no_passages_reaches_the_model(records, monkeypatch):
    door = _with(monkeypatch, {"answerable": True, "answered_from": "records", "cites": [],
                               "text": "You've done 3 of the 5 checks on this topic, and missed question 2."})
    monkeypatch.setattr(retrieval_port, "item_passages", lambda *a, **k: [])
    r = P.aside(_World(), _item_turn("how am I doing on this topic?"))
    assert door.sent and r["source"] == "llm" and "3 of the 5 checks" in r["text"]
    assert r["detail"]["answered_from"] == "records" and not r["detail"]["declined"]


def test_the_call_carries_focus_and_memory(records, monkeypatch):
    _with(monkeypatch, {"answerable": True, "answered_from": "records", "cites": [], "text": "It counts toward your goal."})
    P.aside(_World(), _item_turn("does this count toward my goal?"))
    assert records["focus"] == FOCUS and records["memory_bodies"] == ["preference: short answers"]


def test_a_records_answer_with_an_invented_number_is_rejected(records, monkeypatch):
    door = _with(monkeypatch, {"answerable": True, "answered_from": "records", "cites": [],
                               "text": "You've done 47 checks on this topic."})
    r = P.aside(_World(), _item_turn("how am I doing on this topic?"))
    assert "47" not in r["text"] and r["source"] == "template"
    assert ("side_question", "records answer failed the check") in door.fallbacks


def test_a_records_answer_that_leaks_is_rejected(records, monkeypatch):
    _with(monkeypatch, {"answerable": True, "answered_from": "records", "cites": [],
                        "text": "It's temporal for the counter, spatial for the array."})
    monkeypatch.setattr(kg_read, "item_reveal", lambda item_id: {"answer": "A. Temporal for the counter, spatial for "
                                                                   "the array.", "solution": None, "sources": []})
    r = P.aside(_World(), _item_turn("which one is it"))
    assert "spatial for the array" not in r["text"].lower()


def test_a_notes_answer_without_cites_is_still_rejected(records, monkeypatch):
    door = _with(monkeypatch, {"answerable": True, "answered_from": "notes", "cites": [], "text": "Locality is good."})
    r = P.aside(_World(), _item_turn("explain locality"))
    assert r["source"] == "template" and ("side_question", "no valid citation") in door.fallbacks


def test_a_notes_answer_with_a_model_phone_is_rejected(records, monkeypatch):
    passage = {"id": "n1", "text": "Locality helps caches.", "sources": []}
    monkeypatch.setattr(retrieval_port, "passages", lambda *args, **kwargs: [passage])
    _with(monkeypatch, {"answerable": True, "answered_from": "notes", "cites": ["P1"],
                        "text": "Call 99996 66555 for help."})
    r = P.aside(_World(), _item_turn("explain locality"))
    assert "99996" not in r["text"] and r["source"] == "template"


def test_none_is_the_only_decline(records, monkeypatch):
    _with(monkeypatch, {"answerable": False, "answered_from": "none", "cites": [], "text": ""})
    monkeypatch.setattr(retrieval_port, "item_passages", lambda *a, **k: [])
    r = P.aside(_World(), _item_turn("who won the match"))
    assert r["detail"]["declined"] is True
