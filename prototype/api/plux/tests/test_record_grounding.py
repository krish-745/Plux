"""6 Dec: Plux answers from the student's own record. The card carries the CGPA and the confirmed transcript, and the
claim check backs a number with whatever the model was shown (card, plan, memories, conversation), not only
tool results. A worked example's numbers are teaching, not claims about the student.

    LLM_STORE=sqlite PYTHONPATH=. python -m pytest prototype/api/plux/tests/test_record_grounding.py -q
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api import context
from prototype.api.plux import agent_context, claims, roleplay
from prototype.api.plux.agent import TurnIn, run_turn, shown_text
from prototype.api.plux.ledger import MemoryLedger

CARD = {"programme": "B.Tech in Computer Science and Engineering", "semester": 3, "cgpa": 8.4, "weekly_hours": 6.0,
        "goal": "Software engineer", "completed_courses": 12}


# -- the claim check -------------------------------------------------------------------------------------------
def test_a_cgpa_read_off_the_card_is_backed():
    ctx = {"tool_results": [], "student_text": "what's my cgpa?", "shown": f"Student card: {CARD}"}
    assert claims.check("Your CGPA is 8.4.", ctx)


def test_a_made_up_cgpa_is_still_dropped():
    ctx = {"tool_results": [], "student_text": "what's my cgpa?", "shown": f"Student card: {CARD}"}
    assert not claims.check("Your CGPA is 9.1.", ctx)


def test_numbers_compare_as_numbers():
    ctx = {"tool_results": [], "student_text": "", "shown": "weekly_hours: 6.0, mastery 0.7"}
    assert claims.check("You set aside 6 hours a week.", ctx)
    assert claims.check("You're at 70% on this topic.", ctx)


def test_a_worked_example_is_teaching_not_a_claim():
    ctx = {"tool_results": [], "student_text": "how do I insert into a BST?", "shown": ""}
    assert claims.check("Try inserting 8, 3, 1 and 6 into an empty tree.", ctx)
    assert claims.check("Example: insert 6 into 8 → 3 → 5, so 6 becomes the right child of 5.", ctx)


def test_a_record_number_from_nowhere_is_dropped():
    ctx = {"tool_results": [{"n_items": 3}], "student_text": "", "shown": "semester 3"}
    assert claims.check("You have 3 questions in this check.", ctx)
    assert not claims.check("You have 21 topics left this semester.", ctx)


def test_back_off_line_says_what_happened():
    assert "graph" not in claims.BACK_OFF.lower() and "record" in claims.BACK_OFF.lower()


def test_shown_text_reads_every_text_block():
    msgs = [{"role": "system", "content": "rules"}, {"role": "user", "content": [{"type": "text", "text": "card"}]},
            {"role": "assistant", "content": None, "tool_calls": []}, {"role": "tool", "content": '{"x": 1}'}]
    assert shown_text(msgs) == "rules\ncard\n{\"x\": 1}"


# -- the card ---------------------------------------------------------------------------------------------------
def _world(rows):
    import threading

    profile = SimpleNamespace(credits_done_by_term={1: 20.0, 2: 22.0})
    return SimpleNamespace(lock=threading.Lock(), profile=lambda sid: profile,
                           store=SimpleNamespace(latest_academic_record=lambda sid: rows))


ROW = SimpleNamespace(term=2, course_code="CSX03", credits=4.0, grade=8.0, grade_scale=10.0, result="passed",
                      backlog=False)


def test_card_of_keeps_the_cgpa_and_never_the_name(monkeypatch):
    from prototype.api import views

    monkeypatch.setattr(views, "student_card", lambda w, sid: {**CARD, "name": "A Student", "id": sid, "claims": 2})
    c = context.card_of(_world([]), "U9")
    assert c["cgpa"] == 8.4 and c["completed_courses"] == 12 and c["claims"] == 2
    assert "name" not in c and "id" not in c and "transcript" not in c  # no transcript: no empty key


def test_card_of_carries_the_confirmed_transcript(monkeypatch):
    from prototype.api import views

    monkeypatch.setattr(views, "student_card", lambda w, sid: dict(CARD))
    c = context.card_of(_world([ROW]), "U9", "what grade did I get in CSX03?")
    assert c["transcript"] == ["term 2 CSX03: 8/10, 4 credits, passed"]
    assert c["credits_done_by_term"] == {1: 20.0, 2: 22.0}
    # per-course grades go to the model only when the message is about the record
    assert "transcript" not in context.card_of(_world([ROW]), "U9", "teach me heaps")
    assert context.card_of(_world([ROW]), "U9", "teach me heaps")["cgpa"] == 8.4


def test_the_card_with_a_transcript_fits_its_cap(monkeypatch):
    from prototype.api import views

    rows = [SimpleNamespace(**{**vars(ROW), "term": 1 + i // 6, "course_code": f"CSX{i:02d}"}) for i in range(40)]
    monkeypatch.setattr(views, "student_card", lambda w, sid: dict(CARD, preferences=["short_video"]))
    card = context.card_of(_world(rows), "U9", "show my grades")
    assert len(card["transcript"]) == 40
    assert context.tokens(context._dumps(card)) <= context.CAPS["S2"]


def test_no_transcript_reader_is_a_normal_state():
    class NoStore:
        lock = __import__("threading").Lock()

        def profile(self, sid):
            raise KeyError(sid)

    assert context.transcript_of(NoStore(), "U9") == {"courses": [], "credits_done_by_term": {}}


# -- the whole turn ---------------------------------------------------------------------------------------------
@pytest.fixture
def agent_on(monkeypatch):
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store())
    monkeypatch.setattr(agent_context, "gather", lambda sid, text, page, mem, instr, **k: context.Inputs(
        card=dict(CARD), memory_lines=list(mem), page=page, message=text, instruction=instr))


class Says:
    def __init__(self, text):
        self.text, self.seen = text, []

    def next(self, offered, messages=None):
        self.seen.append(messages)
        return {"text": self.text}


def test_the_agent_answers_the_cgpa_from_the_card(agent_on):
    m = Says("Your CGPA is 8.4. Want to see how it sits against your goal?")
    out = run_turn(TurnIn(student_id="U9", text="what's my CGPA?", context={"page": {"screen": "talk"}}), model=m,
                   ledger=MemoryLedger())
    assert not out.fallback_used and out.sentences[0] == "Your CGPA is 8.4."
    assert not out.blocked
    assert '"cgpa":8.4' in shown_text(m.seen[0]).replace(" ", "")


def test_the_agent_still_drops_an_invented_cgpa(agent_on):
    out = run_turn(TurnIn(student_id="U9", text="what's my CGPA?", context={"page": {"screen": "talk"}}),
                   model=Says("Your CGPA is 9.7."), ledger=MemoryLedger())
    assert out.sentences == [claims.BACK_OFF] and out.blocked[0]["validator"] == "claim"


# -- a list keeps its backed lines (6 Dec: one unbacked total wiped Tuesday's whole list) -------------------------
def test_one_unbacked_line_drops_only_that_line_of_a_list():
    ctx = {"tool_results": [], "student_text": "what's on tuesday?",
           "shown": '{"day": "Tue 8 Dec", "min": 44, "sessions": [{"t": "Formulating a linear programme", "m": 20}, '
                    '{"t": "Permutations and combinations", "m": 12}]}'}
    chunk = ("Coming Tuesday, 8 Dec:\n\n- 20 min: Formulating a linear programme\n- 12 min: Permutations and combinations"
             "\n- 30 min: Graph theory\n\nThat's 62 minutes total.")
    kept = claims.keep(chunk, ctx)
    assert "20 min: Formulating" in kept and "12 min: Permutations" in kept
    assert "Graph theory" not in kept and "62" not in kept
    assert claims.keep("Tuesday has 44 minutes planned.", ctx) == "Tuesday has 44 minutes planned."


def test_a_single_unbacked_sentence_still_goes():
    ctx = {"tool_results": [], "student_text": "", "shown": "weekly_hours: 6"}
    assert claims.keep("You have 9 hours this week.", ctx) == ""
    assert claims.keep("Line one has 9 hours.\nLine two has 7 hours.", ctx) == ""
