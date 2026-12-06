"""The live Board channel (board/live.py): the socket's event order, server grading, barge-in, the SSE fallback, the
voice-copy rule in code and the latency fields. The agent's model is scripted (or the door's fake); no key needed."""
from __future__ import annotations

import json
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

STUDENT = "N01"
REPLY = ("Shortest job first runs the job that needs the least time. It only picks among jobs that have arrived. "
         "Try the one on the Board.")


class Scripted:
    """The agent's model: each next() returns the next step ({"tool", "args"} or {"text"})."""

    def __init__(self, steps: list[dict], delay: float = 0.0) -> None:
        self.steps, self.delay = list(steps), delay

    def next(self, offered, messages=None):
        time.sleep(self.delay)
        return self.steps.pop(0) if self.steps else {"text": "Done."}


@pytest.fixture()
def live(client, monkeypatch):
    from prototype.api.board import live as mod

    monkeypatch.setenv("VOICE", "off")
    monkeypatch.setattr(mod, "GROUND", lambda sid, text: {"skills": [], "near": [], "ms": 0})
    app = FastAPI()
    mod.mount_live(app)
    return mod, TestClient(app)


def script(mod, monkeypatch, steps, delay=0.0):
    monkeypatch.setattr(mod, "MODEL_FACTORY", lambda text: Scripted(steps, delay))


def collect(ws, until: str = "turn_end") -> list:
    out = []
    while True:
        m = ws.receive()
        if m.get("bytes") is not None:
            out.append(m["bytes"])
            continue
        if m.get("text") is None:
            raise AssertionError(f"socket closed: {m}")
        d = json.loads(m["text"])
        out.append(d)
        if d["type"] == until:
            return out


def kinds(events) -> list[str]:
    return [e["type"] if isinstance(e, dict) else "frame" for e in events]


def turn(ws, text: str, voice: bool = False, conversation_id=None):
    ws.send_json({"type": "turn", "text": text, "conversation_id": conversation_id, "voice": voice,
                  "mode": "ptt" if voice else "type"})
    return collect(ws)


LESSON = [{"tool": "open_lesson", "args": {"card": "fcfs_sjf_srtf", "level": None}, "id": "c1"}, {"text": REPLY}]


def test_students_map_personas(live):
    _, tc = live
    got = tc.get("/api/board/students").json()
    assert {s["persona"]: s["id"] for s in got} == {"sde": "N01", "quant": "C011", "pm": "S037"}  # config.DEMO_STUDENTS
    assert all(set(s) == {"id", "persona", "label"} for s in got)


def test_unknown_student_gets_an_error_not_a_hang(live):
    _, tc = live
    with tc.websocket_connect("/api/board/live?student_id=NOPE") as ws:
        assert ws.receive_json()["code"] == "unknown_student"


def test_socket_turn_emits_events_in_order(live, monkeypatch):
    mod, tc = live
    script(mod, monkeypatch, LESSON)
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        assert ws.receive_json() == {"type": "speech", "turn_id": None, "up": False}
        events = turn(ws, "Teach me this one")
    k = kinds(events)
    assert k[0] == "turn_start" and k[-1] == "turn_end"
    assert "frame" not in k and "audio_start" not in k  # voice off: captions only
    first = {name: k.index(name) for name in ("text_delta", "scene_start", "beat", "say")}
    first["tool"] = next(i for i, e in enumerate(events) if e["type"] == "tool" and e["name"] == "open_lesson")
    # the reply's lines go out as soon as it is checked; a lesson the agent picked follows it
    assert first["tool"] < first["text_delta"] < first["say"] < first["scene_start"] < first["beat"]
    assert events[first["tool"]]["result_summary"].startswith("opened")
    assert {e["name"] for e in events if e["type"] == "tool"} >= {"ground", "open_lesson", "pick_lesson"}
    assert "".join(e["text"] for e in events if e["type"] == "text_delta") == REPLY
    scene = events[first["scene_start"]]
    assert (scene["skill_id"], scene["source"], scene["beats"]) == ("fcfs_sjf_srtf", "stock", 3)
    beats = [e for e in events if e["type"] == "beat"]
    assert [b["index"] for b in beats] == [0]  # beat 0 asks, so the turn stops there and waits for the answer
    assert beats[0]["beat"]["name"] == "placement" and beats[0]["beat"]["commands"][-1]["command"] == "board_ask"
    assert len({e["turn_id"] for e in events}) == 1
    latency = events[-1]["latency"]
    assert set(latency) == {"first_text_ms", "first_beat_ms", "first_audio_ms", "total_ms"}
    assert latency["first_text_ms"] is not None and latency["first_beat_ms"] is not None
    assert latency["first_audio_ms"] is None and latency["total_ms"] >= latency["first_beat_ms"]


def test_beat_zero_can_beat_the_reply(live, monkeypatch):
    """The pick runs beside the agent: a lesson the student's words name reaches the Board before a slow reply."""
    mod, tc = live
    script(mod, monkeypatch, [{"text": REPLY}], delay=0.6)
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        events = turn(ws, "Teach me binary search tree insert")
    k = kinds(events)
    assert k.index("beat") < k.index("text_delta")
    assert next(e for e in events if e["type"] == "scene_start")["skill_id"] == "bst_search_insert"
    latency = events[-1]["latency"]
    assert latency["first_beat_ms"] < latency["first_text_ms"]


def test_answers_are_graded_on_the_server(live, monkeypatch):
    mod, tc = live
    script(mod, monkeypatch, LESSON)
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        events = turn(ws, "Teach me this one")
        session = next(e for e in events if e["type"] == "scene_start")["session_id"]
        assert "5" not in json.dumps(next(e for e in events if e["type"] == "beat")["beat"]["commands"][-1])

        ws.send_json({"type": "answer", "session_id": session, "beat": 0, "response": "4"})
        got = collect(ws, until="beat")
        graded = next(e for e in got if e["type"] == "graded")
        assert (graded["correct"], graded["answer"], graded["done"]) == (False, "5", False)
        feedback = next(e for e in got if e["type"] == "say")
        assert feedback["seq"] == graded["feedback_say_seq"] and "5" in feedback["text"]
        # the build beat has no question, so the transfer beat follows at once
        assert collect(ws, until="beat")[-1]["index"] == 2

        ws.send_json({"type": "answer", "session_id": session, "beat": 0, "response": "5"})
        assert collect(ws, until="error")[-1]["code"] == "stale_beat"

        ws.send_json({"type": "answer", "session_id": session, "beat": 2, "response": "3"})
        graded = collect(ws, until="graded")[-1]
        assert (graded["correct"], graded["done"]) == (True, True)
        # the lesson closes on a spoken line after the feedback, never a silent cut to the end card
        says = [ws.receive_json(), ws.receive_json()]
        assert [e["type"] for e in says] == ["say", "say"]
        assert "1 of 2" in says[1]["text"]


def test_interrupt_stops_queued_audio(live, monkeypatch):
    mod, tc = live
    from prototype.api.speech import tts

    monkeypatch.setenv("VOICE", "on")
    monkeypatch.setenv("VOICE_FAKE", "1")

    def slow(say, lang, *a, **k):
        def gen():
            for _ in range(60):
                time.sleep(0.01)
                yield b"\x01\x00" * 2400  # 100 ms each
        return gen()

    monkeypatch.setattr(tts, "open_stream", slow)
    script(mod, monkeypatch, [{"text": REPLY}])
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        assert ws.receive_json()["up"] is True
        ws.send_json({"type": "turn", "text": "Explain it", "conversation_id": None, "voice": True, "mode": "ptt"})
        events = []
        while True:  # up to the first audio frame
            m = ws.receive()
            if m.get("bytes") is not None:
                frame = m["bytes"]
                break
            events.append(json.loads(m["text"]))
        says = [e for e in events if e["type"] == "say"]
        assert len(says) == 2, says
        first = says[0]["seq"]
        assert int.from_bytes(frame[:4], "little") == first
        ws.send_json({"type": "interrupt", "seq": first, "spoken_upto_ms": 300})
        rest = collect(ws)
    started = [e["seq"] for e in rest if isinstance(e, dict) and e["type"] == "audio_start"]
    assert says[1]["seq"] not in started  # the queued line never plays
    end = next(e for e in rest if isinstance(e, dict) and e["type"] == "audio_end" and e["seq"] == first)
    assert end.get("interrupted") is True and end["duration_ms"] < 6000
    ack = next(e for e in rest if isinstance(e, dict) and e["type"] == "interrupted")
    assert ack["stored"] is True and says[1]["seq"] in ack["dropped"]
    conv_id = events[0]["conversation_id"]
    assert mod.CONVERSATIONS.get(conv_id).spoken_upto["seq"] == first
    assert rest[-1]["latency"]["first_audio_ms"] is not None


def sse_events(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_sse_fallback_emits_the_same_events(live, monkeypatch):
    mod, tc = live
    script(mod, monkeypatch, LESSON)
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        socket_kinds = kinds(turn(ws, "Teach me this one"))
    script(mod, monkeypatch, LESSON)
    r = tc.post("/api/board/live/turn", json={"student_id": STUDENT, "text": "Teach me this one"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    events = sse_events(r.text)
    assert kinds(events)[0] == "speech" and kinds(events)[1:] == socket_kinds
    say = next(e for e in events if e["type"] == "say")
    assert say["ref"].startswith("turn:")  # no frames over SSE: the voice comes by ref from /speech/tts
    session = next(e for e in events if e["type"] == "scene_start")["session_id"]
    got = tc.post("/api/board/live/answer",
                  json={"student_id": STUDENT, "session_id": session, "beat": 0, "response": "5"}).json()["events"]
    graded = next(e for e in got if e["type"] == "graded")
    assert graded["correct"] is True and graded["done"] is False  # placement right: the lesson still goes on
    assert tc.post("/api/board/live/interrupt",
                   json={"student_id": STUDENT, "seq": say["seq"], "spoken_upto_ms": 0}).json()["stored"] is True


def test_fake_model_turn_runs_through_the_door(live, monkeypatch):
    """No script: the real agent on the door's fake model (LLM_FAKE=1), streamed through live_model."""
    mod, tc = live
    from prototype.api import llm

    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setattr(llm, "_llm", None)
    monkeypatch.setattr(mod, "MODEL_FACTORY", None)
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        events = turn(ws, "Teach me recursion with the call stack")
    k = kinds(events)
    assert k[0] == "turn_start" and k[-1] == "turn_end" and "error" not in k
    assert "text_delta" in k and "say" in k
    assert next(e for e in events if e["type"] == "scene_start")["skill_id"] == "recursion_call_stack"


# -- the voice-copy rule, in code ------------------------------------------------------------------------------------

def test_say_lines_obey_the_voice_copy_rule():
    from prototype.api.board import live_events as lev

    long = ("Oops, here is a **very** long sentence that keeps going, with clause after clause, and more words than "
            "anyone should ever say aloud in one breath, because it never ends and it carries a citation [N12] too. "
            "Second one. Third one is short. Fourth one is never spoken.")
    lines = lev.say_lines(long)
    assert lines and all(len(line.split()) <= 24 for line in lines)
    for line in lines:
        lev.check_line(line)
    spoken = " ".join(lines)
    assert "Fourth" not in spoken and "Third" in spoken  # at most 3 sentences are spoken
    assert "**" not in spoken and "[N12]" not in spoken and "Oops" not in spoken
    assert "2 jobs" in " ".join(lev.say_lines("There are 2 jobs."))  # numerals stay numerals on screen
    with pytest.raises(ValueError):
        lev.check_line(" ".join(["word"] * 25))
    with pytest.raises(ValueError):
        lev.check_line("One. Two. Three.")


def test_board_say_focus_follows_the_split():
    from prototype.api.board import live_events as lev

    text = " ".join(["alpha"] * 20) + ". Look at the root here."
    at = text.index("root")
    parts = lev.board_say_lines(text, [{"target": "example", "action": "circle", "offset": at}])
    assert len(parts) == 2
    line, focus = parts[1]
    assert focus == [{"ref": "example", "do": "circle", "char": line.index("root")}]


# -- made ahead: the explain lesson at once, the model scene and the next 2 cards in the background ------------------

def test_a_card_without_a_lesson_gets_the_explain_lesson_at_once(live, monkeypatch):
    mod, tc = live
    monkeypatch.setattr(mod, "GROUND", lambda sid, text: {"skills": ["adjacency_matrix"], "near": [], "ms": 0})
    script(mod, monkeypatch, [{"text": REPLY}], delay=0.4)
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        events = turn(ws, "What is this matrix for graphs?")
    k = kinds(events)
    scene = next(e for e in events if e["type"] == "scene_start")
    assert (scene["skill_id"], scene["source"], scene["beats"]) == ("adjacency_matrix", "explain", 3)
    beats = [e for e in events if e["type"] == "beat"]
    assert [b["beat"]["name"] for b in beats] == ["why", "build", "say_back"]  # no question: every beat at once
    assert not any(c["command"] == "board_ask" for b in beats for c in b["beat"]["commands"])
    assert k.index("beat") < k.index("text_delta")  # on the Board before the reply


class FakeRun:
    """Lane D's SceneRun stand-in: 'writes' the card's scene into the cache the way a finished run does."""

    calls: list[str] = []

    def __init__(self, card, *, level, language, seed, cache):
        from prototype.api.board.gen import prompt

        self.card, self.cache = card, cache
        self.key = (card.skill_id, level, language, prompt.scene_version(), seed)

    def events(self):
        from prototype.api.board.live_tools import explain_draft

        FakeRun.calls.append(self.card.skill_id)
        self.cache.put(self.key, {"draft": explain_draft(self.card.skill_id), "mode": "explain"})
        yield {"type": "scene_end"}


def test_next_two_cards_are_made_ahead_and_served_from_cache(live, monkeypatch):
    mod, tc = live
    from prototype.api.board.gen.cache import Pregen, SceneCache

    cache = SceneCache(None)
    monkeypatch.setattr(mod, "SCENES", cache)
    monkeypatch.setattr(mod, "PREGEN", Pregen(cache, FakeRun))
    monkeypatch.setattr(mod, "WARM_IN_FAKE", True)
    monkeypatch.setattr(mod, "hybrid_card", lambda skill: None)  # this test is the make-ahead's own
    FakeRun.calls = []
    script(mod, monkeypatch, [{"text": REPLY}])
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        events = turn(ws, "Teach me recursion with the call stack")
        made = next(e for e in events if e["type"] == "tool" and e["name"] == "make_ahead")
        mod.PREGEN.pool.shutdown(wait=True)
        # only cards a student can open on the Board, computing ones first (a card nobody links to was never seen)
        ahead = ["bst_search_insert", "fcfs_sjf_srtf"]
        assert sorted(FakeRun.calls) == sorted(["recursion_call_stack", *ahead]), made
        assert all(mod.SCENES.get(mod.scene_key(k)) is not None for k in ahead)
        script(mod, monkeypatch, [{"text": REPLY}])
        again = turn(ws, "Teach me binary search tree insert")
    scene = next(e for e in again if e["type"] == "scene_start")
    assert (scene["skill_id"], scene["source"]) == ("bst_search_insert", "cache")


def test_the_make_ahead_respects_the_daily_cap(live, monkeypatch):
    mod, _ = live
    from prototype.api import llm

    monkeypatch.setattr(mod, "WARM_IN_FAKE", True)
    door = llm.get_llm().door
    monkeypatch.setattr(door, "cap_error", lambda: "Daily cap of 500 real calls reached (LLM_DAILY_CAP).")
    assert mod.warm("recursion_call_stack") == []
    monkeypatch.setattr(door, "cap_error", lambda: None)
    monkeypatch.setenv("BOARD_LIVE_WARM", "0")
    assert mod.warm("recursion_call_stack") == []


# -- runtime lints the live channel relies on (found by lane D's audit) ---------------------------------------------

def _recursion_draft():
    from prototype.api.board.stock import stock_scripts

    return stock_scripts()["recursion_call_stack"]


def test_l8_checks_a_number_that_ends_a_sentence():
    from prototype.api.board.runtime import SceneRejected, validate_scene

    draft = _recursion_draft()
    draft["beats"][0]["commands"].insert(-1, {"command": "board_say", "text": "Start from 4."})
    validate_scene(draft, expected_skill="recursion_call_stack")  # 4 is drawn: grounded
    draft = _recursion_draft()
    draft["beats"][0]["commands"].insert(-1, {"command": "board_say", "text": "It ends at 99."})
    with pytest.raises(SceneRejected, match="L8"):
        validate_scene(draft, expected_skill="recursion_call_stack")


def test_g5_one_component_per_slot():
    from prototype.api.board.runtime import SceneRejected, validate_scene
    from prototype.api.board.stock import stock_scenes

    assert len(stock_scenes()) == 10  # every stock lesson still passes
    draft = _recursion_draft()
    draft["beats"][0]["commands"].insert(2, {"command": "board_draw", "id": "other", "slot": "main",
                                             "data": {"component": "stack", "function": "sum", "n": 3}})
    with pytest.raises(SceneRejected, match="G5"):
        validate_scene(draft, expected_skill="recursion_call_stack")


# -- the hybrid lesson: code beat 0 now, the model's beats join (gen/hybrid.py) -------------------------------------

class HeldStream:
    """The model's stream: nothing arrives until `go` is set (or it fails, if `boom`)."""

    def __init__(self, text: str, go, boom: bool = False) -> None:
        from prototype.api.board.gen.tests.test_gen import FakeStream

        self.inner, self.go, self.boom = FakeStream(text), go, boom

    def __iter__(self):
        assert self.go.wait(10), "the test never let the model go"
        if self.boom:
            raise RuntimeError("the model broke")
        yield from self.inner

    def __getattr__(self, name):
        return getattr(self.inner, name)


@pytest.fixture()
def hybrid(live, monkeypatch):
    """A model that may be asked (the fake door), its stream under the test's control, nothing cached."""
    import threading

    from prototype.api.board.gen import generator
    from prototype.api.board.gen.cache import SceneCache

    mod, tc = live
    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setattr(mod, "WARM_IN_FAKE", True)
    monkeypatch.setattr(mod, "SCENES", SceneCache(None))
    go = threading.Event()

    def model(text: str, boom: bool = False) -> None:
        monkeypatch.setattr(generator, "_door_stream", lambda msgs: HeldStream(text, go, boom))

    yield mod, tc, go, model
    go.set()


def _say_a_card(mod, monkeypatch, skill: str) -> None:
    monkeypatch.setattr(mod, "GROUND", lambda sid, text: {"skills": [skill], "near": [], "ms": 0})
    script(mod, monkeypatch, [{"text": REPLY}])


def _settled(mod, skill: str | None = None) -> bool:
    """The hybrid thread is over; with `skill`, also: its scene was cached."""
    import threading

    for _ in range(100):
        if not any(t.name == "board-live-hybrid" for t in threading.enumerate()):
            break
        time.sleep(0.1)
    else:
        return False
    return skill is None or mod.has_lesson(skill)


def _rule(beat: dict) -> bool:
    """The model's own beat 1 in CONTINUE_BST says 'a fork'; the stock lesson never does."""
    return any("a fork" in c.get("text", "") for c in beat["commands"])


def _open_bst(ws) -> str:
    events = turn(ws, "Teach me binary search tree insert")
    assert [e["index"] for e in events if e["type"] == "beat"] == [0]  # beat 0 is code, out before any model beat
    return next(e for e in events if e["type"] == "scene_start")["session_id"]


def test_hybrid_a_scene_whole_by_the_answer_is_swapped_in(hybrid, monkeypatch):
    from prototype.api.board.gen.tests.test_hybrid import CONTINUE_BST

    mod, tc, go, model = hybrid
    model(CONTINUE_BST)
    _say_a_card(mod, monkeypatch, "bst_search_insert")
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        session = _open_bst(ws)
        go.set()
        assert _settled(mod, "bst_search_insert")  # whole, lints passed, cached
        ws.send_json({"type": "answer", "session_id": session, "beat": 0, "response": "x"})
        got = collect(ws, until="beat")
        assert got[-1]["index"] == 1 and _rule(got[-1]["beat"])
        ws.send_json({"type": "answer", "session_id": session, "beat": 2, "response": "x"})  # the model's question
        graded = collect(ws, until="graded")[-1]
    assert (graded["beat"], graded["done"]) == (2, True)


def test_hybrid_a_scene_that_finishes_late_is_only_cached(hybrid, monkeypatch):
    from prototype.api.board.gen.tests.test_hybrid import CONTINUE_BST

    mod, tc, go, model = hybrid
    model(CONTINUE_BST)
    _say_a_card(mod, monkeypatch, "bst_search_insert")
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        session = _open_bst(ws)
        ws.send_json({"type": "answer", "session_id": session, "beat": 0, "response": "x"})  # the model is not done
        got = collect(ws, until="beat")
        assert got[-1]["index"] == 1 and not _rule(got[-1]["beat"])  # the stock lesson plays on
        go.set()
        assert _settled(mod, "bst_search_insert")
    assert mod.lesson_for("bst_search_insert")[1] == "cache"  # the next open is the model's lesson


@pytest.mark.parametrize("cut", [False, True], ids=["failed", "cut"])
def test_hybrid_a_failed_or_cut_model_never_reaches_the_student(hybrid, monkeypatch, cut):
    from prototype.api.board.gen.tests.test_hybrid import CONTINUE_SLA

    mod, tc, go, model = hybrid
    model("\n".join(CONTINUE_SLA.splitlines()[:3]) + "\n" if cut else "", boom=not cut)
    _say_a_card(mod, monkeypatch, "adjacency_matrix")
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        go.set()
        events = turn(ws, "What is this matrix for graphs?")
        assert [e["beat"]["name"] for e in events if e["type"] == "beat"] == ["why", "build", "say_back"]  # the code lesson
        assert _settled(mod)
    assert not mod.has_lesson("adjacency_matrix")  # nothing half-written is cached
    assert mod.lesson_for("adjacency_matrix")[1] == "explain"


def test_an_aside_or_chat_about_the_lesson_never_swaps_the_board(live, monkeypatch):
    mod, tc = live
    script(mod, monkeypatch, LESSON + [{"text": "Fine, thanks."}, *LESSON])
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        first = turn(ws, "Teach me this one")
        conv = next(e for e in first if e["type"] == "turn_start")["conversation_id"]
        assert "scene_start" in kinds(first)
        ws.send_json({"type": "turn", "text": "hi, how are you? recursion is fun", "conversation_id": conv,
                      "voice": False, "mode": "type", "aside": True})
        chat = collect(ws)
        assert "scene_start" not in kinds(chat) and "beat" not in kinds(chat)
        assert "".join(e["text"] for e in chat if e["type"] == "text_delta")
        # no aside flag, but a lesson is open and the student isn't asking to learn: chat only, even if the
        # agent reaches for open_lesson or the words name another card
        third = turn(ws, "why is shortest job first unfair to long jobs?", conversation_id=conv)
        assert "scene_start" not in kinds(third)


def test_a_reply_that_is_only_a_tool_call_still_says_a_line(live, monkeypatch):
    mod, tc = live
    script(mod, monkeypatch, [LESSON[0], {"text": ""}])
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        events = turn(ws, "Teach me this one")
    said = [e["text"] for e in events if e["type"] == "say"]
    assert said and said[0].strip()
    assert "".join(e["text"] for e in events if e["type"] == "text_delta").strip()


def test_board_turns_join_the_students_thread(live, monkeypatch):
    """6 Dec: the Board talks on the student's own thread (plux/chat_store), so the agent's context reads the earlier
    turns from the database, the sidebar shares them, and a reload keeps them."""
    from prototype.api.plux import agent as plux_agent
    from prototype.api.plux import chat_store

    mod, tc = live
    script(mod, monkeypatch, [{"text": REPLY}])
    recorded, seen = [], []
    monkeypatch.setattr(chat_store, "thread_for", lambda sid, tid: {"id": "T-board", "student_id": sid})
    monkeypatch.setattr(chat_store, "record", lambda *a, **k: recorded.append((a, k)))
    real = plux_agent.run_turn

    def spy(inp, *a, **k):
        seen.append(dict(inp.context))
        return real(inp, *a, **k)

    monkeypatch.setattr(plux_agent, "run_turn", spy)
    with tc.websocket_connect(f"/api/board/live?student_id={STUDENT}") as ws:
        ws.receive_json()
        turn(ws, "What is shortest job first?")
    assert seen and seen[0]["thread_id"] == "T-board" and seen[0]["history"] == []
    (sid, tid, _turn_id, text, reply), kw = recorded[0]
    assert (sid, tid, text) == (STUDENT, "T-board", "What is shortest job first?")
    assert reply and kw["page"]["screen"] == "board"
