"""Part 5 v3: the spoken form (v2 test 1 plus v3's T10), the speech routes (v2 tests 2 and 3), and what the browser may
ask the voice to say (T4, T11)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from prototype.api.speech.normalise import MAX_CHARS, int_words, speakable

EXACT = [
    ("Take `CSX06` next.", ["Take C S X zero six next."]),
    ("About 45 minutes.", ["About forty five minutes."]),
    ("You're on v12.", ["You're on version twelve."]),
    ("3.5 hours left.", ["Three point five hours left."]),
    ("40% of the goal.", ["Forty percent of the goal."]),
    ("1,500 questions.", ["One thousand five hundred questions."]),
    ("`stack_operations` comes first.", ["Stack operations comes first."]),
    ("It's $n^2$ time.", ["It's n squared time."]),
    ("Half is $1/2$.", ["Half is one over two."]),
    ("See [N1] the notes [P2].", ["See the notes."]),
    ("**Bold** and _italic_ words.", ["Bold and italic words."]),
    ("```python\nprint(1)\n```", ["The code on screen"]),
    ("$$\\sum_i x_i$$ is the total.", ["The formula on screen is the total."]),
    ("आपकी किश्त 2,800 रुपये है।", ["आपकी किश्त 2,800 रुपये है।"]),
    ("Two passes. Then a steady run!", ["Two passes.", "Then a steady run!"]),
    ("Day 21 is the test.", ["Day twenty one is the test."]),
    ("2 of 3 checks.", ["Two of three checks."]),
    ("100 lakh", ["One hundred lakh"]),
]


@pytest.mark.parametrize("text,expected", EXACT)
def test_speakable_exact(text, expected):
    assert speakable(text) == expected


PROPERTY = [
    "Your plan is on v7 and you have 12 hours a week, 3 of them on CSX06.",
    "Proven means 2 passes on different questions; 0.72 is your estimate for `dynamic_programming`.",
    "MA204 moves to semester 6 and CSX07 to semester 7, so 18 credits fit.",
    "Recursion needs a base case, a recursive case, and the call stack to unwind; without a base case the stack "
    "overflows, which is why your answer to question 3 was marked wrong in the last check on day 14.",
    "**Next:** `graph_traversal`, about 30 minutes [N2].",
    "Use $O(n \\log n)$ sorting when n is above 1,000.",
    "Week 3: 4 blocks, 120 minutes each.",
    "You scored 85% on the mock, and 92.5% on the one before.",
    "HSX03 is an elective; IKX01 is compulsory.",
    "Inserting into a heap takes $\\log n$ steps, and building one takes n.",
]


@pytest.mark.parametrize("text", PROPERTY)
def test_english_has_no_digits_no_markup_and_short_sentences(text):
    out = speakable(text)
    assert out
    for s in out:
        assert not re.search(r"\d", s), s  # the Indus normaliser would read digits in Hindi (T10)
        assert not re.search(r"[`*_#\[\]$]", s), s
        assert len(s) <= MAX_CHARS + 2, (len(s), s)


def test_course_names_are_said_once():
    named: set = set()
    a = speakable("CSX06 first, then CSX06 again.", name_of=lambda c: "Data Structures", named=named)
    assert a == ["Data Structures, C S X zero six, first, then C S X zero six again."]


def test_indian_number_words():
    assert int_words(250000) == "two lakh fifty thousand"
    assert int_words(10_000_000) == "one crore"
    assert int_words(105) == "one hundred and five"


# ---------------- routes ----------------

def _sid(i: int) -> str:
    from prototype.api.engine import world

    ids = list(world().student_ids)
    return ids[i % len(ids)]


def test_speech_off_turns_everything_off(client, monkeypatch):
    monkeypatch.setenv("SPEECH", "off")
    c = client.get("/api/speech/config").json()
    assert c["enabled"] is False and c["tts"]["available"] is False and c["stt"] == {}


def test_a_speech_turn_carries_say_and_refs_and_the_listening_line(client, monkeypatch):
    from prototype.api import context

    seen = {}
    real = context.build

    def spy(inp, **k):
        seen["instruction"] = inp.instruction
        return real(inp, **k)

    monkeypatch.setattr(context, "build", spy)
    sid = _sid(90)
    body = client.post("/api/professor/turn/stream", json={"student_id": sid, "text": "why did my plan change?",
                                                           "modality": "speech"}).text
    events = [(b.split("\n")[1][7:], json.loads(b.split("\n")[2][6:])) for b in body.strip().split("\n\n")]
    sentences = [d for e, d in events if e == "sentence"]
    assert sentences and all(d["say_refs"] and d["say"] for d in sentences)
    final = events[-1][1]
    assert final["say"] and final["say_refs"]
    for ref in final["say_refs"]:  # every ref resolves for this student (T11)
        r = client.get(f"/api/students/{sid}/speech/tts", params={"ref": ref})
        assert r.status_code in (200, 503)  # 503: no voice container under test
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT modality FROM p1_turns WHERE client_turn_id=%s AND role='student'", (final["turn_id"],))
        assert cur.fetchone()["modality"] == "speech"


def test_the_tts_route_refuses_foreign_and_made_up_refs_and_any_text(client, monkeypatch):
    from prototype.api.speech import spoken

    monkeypatch.setenv("VOICE_FAKE", "1")
    a, b = _sid(91), _sid(92)
    spoken.put("turn:testturn:1", a, "Hello there.")
    assert client.get(f"/api/students/{a}/speech/tts", params={"ref": "turn:testturn:1"}).status_code == 200
    assert client.get(f"/api/students/{b}/speech/tts", params={"ref": "turn:testturn:1"}).status_code == 404
    assert client.get(f"/api/students/{a}/speech/tts", params={"ref": "turn:nope:9"}).status_code == 404
    assert client.get(f"/api/students/{a}/speech/tts", params={"ref": "text:Say anything"}).status_code == 404
    r = client.get(f"/api/students/{a}/speech/tts", params={"ref": "turn:testturn:1", "text": "evil"})
    assert r.status_code == 200 and r.content == b"\x00\x00" * 4800  # the text parameter does nothing
    assert client.get("/api/speech/tts", params={"ref": "tpl:voice.cancelled"}).status_code == 200
    assert client.get("/api/speech/tts", params={"ref": "tpl:not.a.key"}).status_code == 404


def test_every_spoken_key_in_copy_exists_in_lines():
    from prototype.api.speech import lines

    copy = (Path(__file__).resolve().parents[2] / "web" / "lib" / "copy.ts").read_text(encoding="utf-8")
    m = re.search(r"export const SPOKEN_KEYS = \[(.*?)\]", copy, re.S)
    assert m, "lib/copy.ts must export SPOKEN_KEYS"
    keys = re.findall(r'"([a-z_.]+)"', m.group(1))
    assert keys and not [k for k in keys if k not in lines.LINES]
    for k, v in lines.LINES.items():  # hand-written for the ear: no digits, no symbols
        assert not re.search(r"[\d`*#$]", v), k


def test_the_voice_service_lock_has_every_file_the_loader_needs():
    lock = (Path(__file__).resolve().parents[2] / "voice" / "models.lock").read_text(encoding="utf-8")
    paths = {ln.split()[2] for ln in lock.splitlines() if ln.strip() and not ln.startswith("#")}
    assert {"model.safetensors", "tokenizer.model", "voices/inaya.safetensors", "config.yaml", "speak.py"} <= paths
    assert all(len(ln.split()[3]) == 64 for ln in lock.splitlines() if ln.strip() and not ln.startswith("#"))


def test_maths_is_read_as_words_not_symbols():
    from prototype.api.speech.normalise import speakable

    assert speakable("factorial(4) = 4 × factorial(3), so it returns 24.") == [
        "Factorial of four equals four times factorial of three, so it returns twenty four."]
    assert speakable("f(n) = n * f(n-1)") == ["F of n equals n times f of n minus one"]
    assert speakable("Is x > 0?") == ["Is x greater than zero?"]
    # words with hyphens and times of day stay as they are
    assert speakable("A well-known 3-step check.") == ["A well-known three-step check."]
