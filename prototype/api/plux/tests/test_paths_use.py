"""B-2a.3: what each path label does, in process (SeedStores). A answers the card in code; B gets code's answer and
falls back to it; C gets notes and may cite only those; E on a practice question gets hints only."""
from __future__ import annotations

from prototype.api.plux import kgdata
from prototype.api.plux.agent import HINTS_ONLY, TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger
from prototype.api.plux.stores import APPROVED, DECLINED, SeedStores


class _Never:
    def next(self, *a, **k):
        raise AssertionError("path A makes no model call")


class _Says:
    def __init__(self, text):
        self.text, self.seen = text, []

    def next(self, offered, messages=None):
        self.seen.append(messages)
        return {"text": self.text}


class _Down:
    def next(self, *a, **k):
        e = TimeoutError("down")
        raise e


def _turn(text, ctx=None, model=None, stores=None):
    return run_turn(TurnIn("s1", text, context=ctx or {}), model=model, ledger=MemoryLedger(), sleep=lambda s: None,
                    stores=stores or SeedStores())


def test_a_typed_yes_on_an_open_card_approves_with_no_model_call():
    st = SeedStores()
    out = _turn("go ahead", {"page": {"proposal_id": 7}}, _Never(), st)
    assert out.path == "A" and out.sentences == [APPROVED] and st.answers[-1]["status"] == "approved"


def test_a_tap_declines_with_no_model_call():
    st = SeedStores()
    out = _turn("", {"tap": {"action": "decline", "proposal_id": 8}}, _Never(), st)
    assert out.sentences == [DECLINED] and st.answers[-1] == {"student_id": "s1", "proposal_id": 8,
                                                              "status": "declined"}


def test_yes_with_no_card_open_is_not_an_approval():
    out = _turn("go ahead", {"page": {"screen": "today"}}, _Says("What would you like to change?"))
    assert out.path == "D" and not out.sentences[0].lower().startswith(("done", "approved"))


def test_b_hands_the_model_code_s_answer():
    m = _Says("Next up is binary search.")
    _turn("what should I do next", {"page": {"card": "binary-search"}}, m)
    assert "Code's answer" in m.seen[0][-1]["content"]


def test_b_falls_back_to_the_same_real_answer_twice():
    a = _turn("what should I do next", {"page": {"card": "binary-search"}}, _Down())
    b = _turn("what should I do next", {"page": {"card": "binary-search"}}, _Down())
    assert a.sentences == b.sentences and a.sentences[0].startswith("Next up:") and a.fallback_used


def test_c_cites_only_the_notes_this_turn_returned():
    notes = SeedStores().ground("s1", "explain dynamic programming", None)
    assert notes, "the seed graph has notes on dynamic programming"
    good, bad = notes[0]["id"], "N-made-up-99"
    out = _turn("explain dynamic programming", {}, _Says(f"It splits a problem into parts [{good}]. "
                                                          f"It always runs in linear time [{bad}]."))
    assert out.path == "C"
    assert any(good in s for s in out.sentences) and not any(bad in s for s in out.sentences)
    assert {"validator": "cite", "sentence": f"It always runs in linear time [{bad}]."} in out.blocked
    assert out.cites == [good]


def test_e_on_a_practice_question_is_hints_only():
    m = _Says("Think about what the loop keeps the same each time.")
    out = _turn("what does this question mean", {"page": {"practice_question": "q-17"}}, m)
    assert out.path == "E" and HINTS_ONLY in m.seen[0][-1]["content"]


def test_kgdata_still_backs_the_seed_store():
    assert kgdata.known("binary-search") or kgdata.graph().names  # the seed graph loaded
