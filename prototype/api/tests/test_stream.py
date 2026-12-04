"""WP 7 (Part 2 §2.7): one checked sentence at a time over server-sent events."""

from __future__ import annotations

import json
import time
import uuid

from prototype.api import db, stream


def _sid(i: int) -> str:
    from prototype.api.engine import world

    return list(world().student_ids)[i]


def _events(body: bytes | str) -> list[tuple[str, dict]]:
    text = body.decode() if isinstance(body, bytes) else body
    out = []
    for block in text.strip().split("\n\n"):
        ev = next((ln[7:] for ln in block.split("\n") if ln.startswith("event: ")), None)
        data = next((ln[6:] for ln in block.split("\n") if ln.startswith("data: ")), None)
        if ev:
            out.append((ev, json.loads(data)))
    return out


def test_the_splitter_keeps_abbreviations_codes_decimals_and_devanagari():
    assert stream.split_all("Take CSX06 first. It is 3.5 credits, e.g. a light load. Done!") == [
        "Take CSX06 first.", "It is 3.5 credits, e.g. a light load.", "Done!"]
    assert stream.split_all("Dr. Rao teaches it. Okay") == ["Dr. Rao teaches it.", "Okay"]
    assert stream.split_all("पहला वाक्य। दूसरा वाक्य।") == ["पहला वाक्य।", "दूसरा वाक्य।"]
    sp = stream.Splitter()
    assert sp.feed("One sent") == [] and sp.feed("ence. Two") == ["One sentence."] and sp.flush() == ["Two"]


class _Res:
    def __init__(self):
        self.ok, self.error_kind = True, None


class _Stream:
    def __init__(self, pieces):
        self.pieces, self.result = pieces, None

    def __iter__(self):
        def gen():
            try:
                yield from self.pieces
            finally:
                self.result = _Res()
        return gen()

    def events(self):  # the door's stream gives ("thinking"|"text", piece); this stub only has text
        it = iter(self)
        try:
            for p in it:
                yield ("text", p)
        finally:
            it.close()


class _PlantedLLM:
    """Four sentences; the third names a course code that is in no fact."""

    class ds:
        llm_fake = False

    def stream(self, kind, msgs):
        return _Stream(["Your plan moved. ", "It moved because of a check. ", "Take ZQX99 next. ",
                        "That is all."])

    def note_fallback(self, *a):
        pass


class _SplitPhoneLLM(_PlantedLLM):
    def stream(self, kind, msgs):
        return _Stream(["Call 1. ", "1. ", "2. ", "That is the number."])


def test_a_planted_bad_sentence_stops_the_stream_and_the_template_stands_in(client, monkeypatch):
    from prototype.api import professor

    sid = _sid(40)
    monkeypatch.setattr(professor, "get_llm", lambda: _PlantedLLM())
    ctid = uuid.uuid4().hex
    r = client.post("/api/professor/turn/stream", json={"student_id": sid, "text": "why did my plan change?",
                                                       "client_turn_id": ctid})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    evs = _events(r.content)
    kinds = [e for e, _ in evs]
    assert kinds[0] == "ack" and kinds[-1] == "final"
    sentences = [d["text"] for e, d in evs if e == "sentence"]
    final = evs[-1][1]
    assert final["source"] == "template" and "ZQX99" not in final["text"]
    assert " ".join(sentences).split() == final["text"].split()
    assert "Your plan moved." not in sentences
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_turns WHERE client_turn_id=%s AND role='professor'", (ctid,))
        assert cur.fetchone()["n"] == 1


def test_phone_split_across_model_sentences_is_not_streamed(client, monkeypatch):
    from prototype.api import professor

    monkeypatch.setattr(professor, "get_llm", lambda: _SplitPhoneLLM())
    response = client.post("/api/professor/turn/stream", json={
        "student_id": _sid(40), "text": "why did my plan change?", "client_turn_id": uuid.uuid4().hex,
    })
    events = _events(response.content)
    assert response.status_code == 200
    sentences = [d["text"] for event, d in events if event == "sentence"]
    assert "Call 1." not in sentences
    assert events[-1][1]["source"] == "template"


def test_rules_routed_turns_ack_and_speak_fast(client):
    sid = _sid(41)
    t0 = time.perf_counter()
    with client.stream("POST", "/api/professor/turn/stream", json={"student_id": sid, "text": "hi"}) as r:
        first = {}
        buf = ""
        for chunk in r.iter_text():
            buf += chunk
            for e, _ in _events(buf):
                first.setdefault(e, time.perf_counter() - t0)
            if "sentence" in first:
                break
    assert first["ack"] < 2.0 and first["sentence"] < 2.0  # the eval holds the 100 ms / 300 ms bars on a warm server


def test_the_json_route_returns_what_the_stream_returns(client):
    sid = _sid(42)
    s = _events(client.post("/api/professor/turn/stream", json={"student_id": sid, "text": "am I ready?"}).content)
    j = client.post("/api/professor/turn", json={"student_id": sid, "text": "am I ready?"}).json()
    final = s[-1][1]
    assert final["text"] == j["text"] and final["intent"] == j["intent"] and final["source"] == j["source"]
    said = " ".join(d["text"] for e, d in s if e == "sentence")
    assert said.split() == final["text"].split()
