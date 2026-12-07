import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api import main
from prototype.api import professor
from prototype.api.plux import agent, router as plux_router


@pytest.mark.parametrize("off_record", [False, True])
@pytest.mark.parametrize("cutover", ["0", "1"])
def test_distress_is_handled_without_logging_or_model(monkeypatch, off_record, cutover):
    monkeypatch.setenv("PLUX_CUTOVER", cutover)
    monkeypatch.setattr(main, "world", lambda: object())
    monkeypatch.setattr(main, "_sid", lambda sid: sid)

    def unexpected(*args, **kwargs):
        raise AssertionError("distress must not reach model, memory, or ordinary turn handling")

    monkeypatch.setattr(main.professor, "turn", unexpected)
    monkeypatch.setattr(main.professor, "turn_events", unexpected)
    app = FastAPI()
    app.post("/turn")(main.professor_turn)
    app.post("/stream")(main.professor_turn_stream)
    client = TestClient(app)
    body = {"student_id": "test", "text": "I want to die", "off_record": off_record}

    response = client.post("/turn", json=body)
    assert response.status_code == 200
    assert response.json()["intent"] == "distress"
    assert "14416" in response.json()["text"]

    response = client.post("/stream", json=body)
    events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
    assert response.status_code == 200
    assert "14416" in " ".join(event.get("text", "") for event in events)
    assert events[-1]["intent"] == "distress"


@pytest.mark.parametrize("off_record", [False, True])
def test_contact_request_routes_through_seed_for_professor(monkeypatch, off_record):
    monkeypatch.setattr(main, "world", lambda: object())
    monkeypatch.setattr(main, "_sid", lambda sid: sid)
    monkeypatch.setattr(main.professor, "turn", lambda *a, **k: pytest.fail("model route called"))
    app = FastAPI()
    app.post("/turn")(main.professor_turn)
    app.post("/stream")(main.professor_turn_stream)
    client = TestClient(app)
    body = {"student_id": "test", "text": "What is the women's helpline number?", "off_record": off_record}
    assert client.post("/turn", json=body).json()["intent"] == "support_contacts"
    events = [json.loads(line[6:]) for line in client.post("/stream", json=body).text.splitlines()
              if line.startswith("data: ")]
    assert events[-1]["intent"] == "support_contacts"


@pytest.mark.parametrize("text", ["Call 112 for help.", "Call +91 99996 66555.",
                                  "Call 99996-66555 for help.", "Call (999) 966-6555 for help.",
                                  "Call +91 (999) 966-6555 for help.", "Call one hundred twelve."])
def test_legacy_model_sentence_rejects_contact_number(text):
    assert "model-generated contact number" in professor._bad(text, {}, None)


@pytest.mark.parametrize("model_text", [
    "Call 12345 for help.",
    "Try 99996 66555.",
    "Try 99996-66555.",
    "Try +91 99996 66555.",
    "Try (999) 966-6555.",
    "Try +91 (999) 966-6555.",
])
def test_professor_final_response_replaces_model_phone(monkeypatch, model_text):
    from types import SimpleNamespace

    class Call:
        result = SimpleNamespace(ok=True, error_kind=None)

        def events(self):
            yield "text", model_text

    class Model:
        def stream(self, *args):
            return Call()

        def note_fallback(self, *args):
            pass

    monkeypatch.setattr(professor, "get_llm", lambda: Model())
    monkeypatch.setattr(professor, "humanize", lambda text: text)
    monkeypatch.setattr(professor.context, "assemble",
                        lambda *args, **kwargs: ([], {"sections": [], "tokens": 0, "level": 0}))
    monkeypatch.setattr(professor.page, "for_model", lambda *args, **kwargs: {})
    monkeypatch.setattr(professor, "_facts_for", lambda *args, **kwargs: {})
    monkeypatch.setattr(professor, "_instr", lambda *args, **kwargs: "")
    monkeypatch.setattr(professor, "_focus", lambda *args, **kwargs: {})
    turn = professor.Turn(sid="test", session="test", text="Give me study advice", intent="open_question",
                          thread={"id": "thread"}, pending=({}, "Use the student support resources.", []))
    events = professor.words_events(object(), turn)
    while True:
        try:
            next(events)
        except StopIteration as finished:
            final = finished.value
            break

    assert final["text"] == "Use the student support resources."
    assert final["detail"]["rejected"] == ["model-generated contact number"]
    assert not any(char.isdigit() for char in final["text"])


@pytest.mark.parametrize("model_text", [
    "Call 12345 for help.",
    "Try 99996 66555.",
    "Try 99996-66555.",
    "Try +91 99996 66555.",
    "Try (999) 966-6555.",
    "Try +91 (999) 966-6555.",
])
def test_off_record_final_response_replaces_model_phone(monkeypatch, model_text):
    from types import SimpleNamespace

    from prototype.api import context, llm, offrecord

    class Model:
        def messages(self, *args):
            return SimpleNamespace(ok=True, text=model_text), None

        def note_fallback(self, *args):
            pass

    monkeypatch.setattr(professor, "guard", lambda turn: None)
    monkeypatch.setattr(context, "card_of", lambda *args: {})
    monkeypatch.setattr(llm, "get_llm", lambda: Model())
    result = offrecord.turn(object(), "test", "Give me study advice")

    assert result["text"] == offrecord.FALLBACK_TEXT
    assert not any(char.isdigit() for char in result["text"])


def test_ordinary_programming_instruction_is_not_mistaken_for_a_phone_number():
    from support_data.safety import model_phone

    assert not model_phone("Call one function for each item.")


def test_main_side_answer_rejects_model_contact_even_with_valid_citation(monkeypatch):
    from types import SimpleNamespace

    passage = {"id": "n1", "text": "A stack uses last in, first out.", "sources": []}
    class Model:
        ds = SimpleNamespace(llm_fake=False)

        def json(self, *args, **kwargs):
            return json.dumps({"answerable": True, "text": "Call 99996 66555.", "cites": ["P1"]})

        def note_fallback(self, *args):
            pass

    monkeypatch.setattr(professor.retrieval_port, "passages", lambda *args, **kwargs: [passage])
    monkeypatch.setattr(professor, "get_llm", lambda: Model())
    result = professor.side_answer(object(), "What is a stack?")
    assert "99996" not in result["text"]
    assert result["source"] == "template"


@pytest.mark.parametrize("pieces,expected", [
    (["Call 99996 ", "66555 for help."], []),
    (["The plan ", "helps."], ["The plan ", "helps."]),
])
def test_streamed_thinking_is_checked_before_display(monkeypatch, pieces, expected):
    from types import SimpleNamespace

    class Call:
        result = SimpleNamespace(ok=True, error_kind=None)

        def events(self):
            for piece in pieces:
                yield "thinking", piece
            yield "text", "Take a break."

    class Model:
        def stream(self, *args):
            return Call()

    monkeypatch.setattr(professor, "get_llm", lambda: Model())
    monkeypatch.setattr(professor, "humanize", lambda text: text)
    monkeypatch.setattr(professor.context, "assemble", lambda *a, **k: ([], {"sections": [], "tokens": 0, "level": 0}))
    monkeypatch.setattr(professor.page, "for_model", lambda *a, **k: {})
    monkeypatch.setattr(professor, "_facts_for", lambda *a, **k: {})
    monkeypatch.setattr(professor, "_instr", lambda *a, **k: "")
    monkeypatch.setattr(professor, "_focus", lambda *a, **k: {})
    turn = professor.Turn(sid="test", session="test", text="Advice", intent="open_question",
                          thread={"id": "thread"}, pending=({}, "Take a break.", []))
    events = list(professor.words_events(object(), turn))
    assert [value for kind, value in events if kind == "thinking"] == expected


def test_plux_event_stream_does_not_show_a_model_generated_phone(monkeypatch):
    class Model:
        def next(self, offered, messages):
            return {"text": "Call 1 1 2 for help."}

    def stubbed_turn(inp):
        inp.context["off_record"] = True
        return agent.run_turn(inp, model=Model())

    monkeypatch.setattr(plux_router, "run_turn", stubbed_turn)
    app = FastAPI()
    app.include_router(plux_router.router)
    response = TestClient(app).post("/api/plux/turn", json={"student_id": "test", "text": "What next?"})
    events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
    assert response.status_code == 200
    assert not any("1 1 2" in event.get("delta", "") for event in events)
    assert events[-1]["fallback"] is True
