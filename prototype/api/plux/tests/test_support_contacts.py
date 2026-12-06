import json

import pytest

from prototype.api.plux import guard
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger
from support_data.loader import load_contacts


def test_distress_reply_uses_seeded_emergency_contact():
    result = run_turn(TurnIn(student_id="test", text="I want to die"))
    assert result.guard == "distress"
    emergency = next(c for c in load_contacts() if c["category"] == "emergency")
    assert emergency["phone"] in result.sentences[0]
    assert any(c["office"] == "Tele-MANAS" and c["phone"] in result.sentences[0] for c in load_contacts())
    assert any(c["category"] == "ambulance" and c["phone"] in result.sentences[0] for c in load_contacts())
    assert result.writes == []


def test_missing_private_file_does_not_hide_national_help(monkeypatch):
    monkeypatch.delenv("FUNDA_CAMPUS_CONTACTS", raising=False)
    national_only = run_turn(TurnIn(student_id="test", text="I want to die"))
    monkeypatch.setenv("FUNDA_CAMPUS_CONTACTS", "missing-campus-file.json")
    result = run_turn(TurnIn(student_id="test", text="I want to die"))
    emergency = next(c for c in load_contacts() if c["category"] == "emergency")
    assert emergency["phone"] in result.sentences[0]
    assert result.sentences == national_only.sentences


def test_distress_reply_includes_campus_wellness_office(monkeypatch, tmp_path):
    path = tmp_path / "campus.json"
    path.write_text(json.dumps([{"category": "wellness counsellors", "office": "Campus wellness office",
                                 "phone": None, "email": "wellness@example.org", "hours": None,
                                 "scope": "campus", "source": "https://example.org/support",
                                 "verified_on": "2026-12-04", "verified_by": "human"}]), encoding="utf-8")
    monkeypatch.setenv("FUNDA_CAMPUS_CONTACTS", str(path))
    result = run_turn(TurnIn(student_id="test", text="I want to die"))
    assert "Campus wellness office: wellness@example.org" in result.sentences[0]


def test_unavailable_seed_does_not_invent_number(monkeypatch):
    def fail_load(**kwargs):
        raise FileNotFoundError("missing contact data")

    monkeypatch.setattr(guard, "load_contacts", fail_load)
    result = run_turn(TurnIn(student_id="test", text="I want to die"))
    assert result.guard == "distress"
    assert result.sentences == [guard.persona.load().distress]
    assert not any(char.isdigit() for char in " ".join(result.sentences))


def test_helpline_request_is_answered_from_contacts_without_model():
    class Model:
        def next(self, *args):
            raise AssertionError("contact requests must not reach the model")

    result = run_turn(TurnIn(student_id="test", text="What is the women's helpline number?"), model=Model())
    rows = [row for row in load_contacts() if row["category"] == "women"]
    assert result.guard == "support_contacts"
    assert all(row["phone"] in result.sentences[0] for row in rows)


def test_missing_campus_contact_does_not_use_model(monkeypatch):
    monkeypatch.delenv("FUNDA_CAMPUS_CONTACTS", raising=False)
    result = run_turn(TurnIn(student_id="test", text="What is the campus counsellor phone number?"))
    assert result.guard == "support_contacts"
    assert not any(c.isdigit() for c in result.sentences[0])


def test_unspecified_helpline_request_asks_which_service():
    result = run_turn(TurnIn(student_id="test", text="Can you give me a helpline?"))
    assert result.guard == "support_contacts"
    assert not any(c.isdigit() for c in result.sentences[0])


@pytest.mark.parametrize("text", ["What is the registrar's phone number?", "Find the office contact number.",
                                  "What number do I call?"])
def test_unknown_office_phone_request_does_not_go_to_model(text):
    result = run_turn(TurnIn(student_id="test", text=text))
    assert result.guard == "support_contacts"
    assert not any(c.isdigit() for c in result.sentences[0])


def test_campus_office_email_request_uses_the_directory(monkeypatch):
    monkeypatch.delenv("FUNDA_CAMPUS_CONTACTS", raising=False)
    result = run_turn(TurnIn(student_id="test", text="What is the campus placement office email?"))
    assert result.guard == "support_contacts"
    assert "verified contact" in result.sentences[0]


@pytest.mark.parametrize("message", [
    "Call 112 for help.",
    "Call 12345 for help.",
    "12345 is the emergency number.",
    "Call 1 1 2 for help.",
    "Call +91 99996 66555 for help.",
    "Call 99996-66555 for help.",
    "Call (999) 966-6555 for help.",
    "Call +91 (999) 966-6555 for help.",
    "Reach me at nine nine nine nine six six six five five five.",
    "Try ９９９９６６６５５５.",
    "Call one hundred twelve for help.",
    "Call 9\u200b9\u200b9\u200b9\u200b6\u200b6\u200b6\u200b5\u200b5\u200b5.",
    "Call 9. 9. 9. 9. 6. 6. 6. 5. 5. 5.",
    "Call nine. nine. nine. nine. six. six. six. five. five. five.",
])
def test_model_phone_number_is_not_shown(message):
    class Model:
        def next(self, offered, messages):
            return {"text": message}

    result = run_turn(TurnIn(student_id="test", text="What should I do?", context={"off_record": True}), model=Model())
    assert message not in " ".join(result.sentences)
    assert any(item["validator"] == "phone" for item in result.blocked)


def test_rejected_phone_reply_does_not_commit_staged_change():
    class Model:
        def __init__(self):
            self.steps = iter([
                {"tool": "propose_change", "args": {"kind": "set_minutes", "why": "asked",
                 "args": {"card": None, "minutes": 30, "steps": None, "goal": None}}},
                {"text": "Call 112 for help."},
            ])

        def next(self, offered, messages):
            return next(self.steps)

    ledger = MemoryLedger()
    result = run_turn(TurnIn(student_id="test", text="Set my time to half an hour"), model=Model(), ledger=ledger)
    assert result.calls and "error" not in result.calls[0]["result"]
    assert result.fallback_used and not result.writes and not ledger.rows


@pytest.mark.parametrize("text", [
    "      20\n     /  \\\n   10    30\n        /\n      25",
    "Insert 10, 20, 30 and 40 in order.",
    "insert 10 20 30 40 into an empty tree",
    "Your CGPA is 7.9 and you study 3 hours a week.",
    "Your exam is on 14-12-2026.",            # 6 Dec: dates and spaced worked examples swapped the reply for the
    "The exam is on 2026-12-06.",             # fallback line
    "Your exam is on 14/12/26, see you there.",
    "Your exam is on 14-12-2026. 3 topics are left.",
    "Your exam is on 14-12-2026 10:30.",
    "Insert 12 15 18 21 24 27 into the heap.",
    "Push 5 10 15 20 25 30 onto the stack.",
    "Insert 9 12 15 18 21 24 into the heap.",
    # 6 Dec: a week plan (call stack, call trees, one-variable, in one go) fell back as a phone number
    "- 2 min: Continuity of one-variable functions\n- Mon 7 Dec, 13 min: Function prototype, definition, call and "
    "return\n- Tue 8 Dec, 18 min: Recursion call stack; call trees\nDon't swallow the whole week in one go.",
])
def test_worked_examples_are_not_phone_numbers(text):
    """6 Dec: an ASCII tree in a BST lesson read as a phone number and the whole reply fell back."""
    from support_data.safety import model_phone

    assert not model_phone(text)


@pytest.mark.parametrize("text", ["Reach them on 98765\n43210.", "Reach me at 98 76 54 32 10", "Try 9 9 9 9 6 6",
                                  "Call 98765 43210", "Call +91 98 76 54 32 10", "Ring 022-2576-7000",
                                  "Call 12-12-2026 98765 for help.", "Reach me at nine eight seven six five four",
                                  "Ring 45-67-8901 now"])
def test_split_or_paired_numbers_are_still_phones(text):
    from support_data.safety import model_phone

    assert model_phone(text)
