"""The server voice without models (TTS_FAKE=1): the contract the API relies on, and the sentence splitter.

    cd prototype/tts && TTS_FAKE=1 uv run --python 3.12 --no-project --with fastapi --with httpx --with numpy \\
        --with onnxruntime --with pytest python -m pytest -q test_tts.py
"""

from __future__ import annotations

import os

os.environ["TTS_FAKE"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

import app  # noqa: E402
import numpy as np  # noqa: E402

from engines import _resample, sentences  # noqa: E402

client = TestClient(app.app)


def test_the_stream_is_24k_pcm_and_unknown_engines_are_refused():
    r = client.post("/tts/stream", json={"text": "Hi.", "engine": "supertonic", "voice": "F1", "steps": 5})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/L16;rate=24000;channels=1"
    assert len(r.content) == 24000 // 5 * 2  # 200 ms of silence
    assert client.post("/tts/stream", json={"text": "Hi.", "engine": "indus"}).status_code == 422
    assert client.post("/tts/stream", json={"text": "Hi.", "engine": "kokoro"}).status_code == 422
    assert client.post("/tts/stream", json={"text": "", "engine": "supertonic"}).status_code == 422
    assert client.post("/tts/stream", json={"text": "Hi.", "engine": "supertonic", "steps": 11}).status_code == 422
    assert client.get("/health").json()["ok"] is True


def test_the_first_piece_is_cut_early_so_the_first_sound_comes_sooner():
    assert sentences("Recursion is when a function calls itself, with a smaller piece of the problem each time. "
                     "That is the idea.") == ["Recursion is when a function calls itself,",
                                              "with a smaller piece of the problem each time.", "That is the idea."]


def test_only_the_first_sentence_is_cut_at_a_comma():
    assert sentences("Hi. You scored 14 out of 20 on graphs! Let us spend 25 minutes on paths before Friday, then rest.") \
        == ["Hi. You scored 14 out of 20 on graphs!", "Let us spend 25 minutes on paths before Friday, then rest."]


def test_short_lines_and_empty_text():
    assert sentences("Yes.") == ["Yes."]
    assert sentences("  ") == []
    assert sentences("...") == []


def test_a_long_sentence_with_no_stop_is_cut_at_a_space():
    words = " ".join(["word"] * 60)  # 299 characters, no punctuation
    out = sentences(words)
    assert len(out) >= 2 and all(len(s) <= 160 for s in out) and " ".join(out) == words


def test_supertonic_audio_is_resampled_to_24k_without_scipy():
    t = np.arange(44100) / 44100
    y = _resample(np.sin(2 * np.pi * 440 * t).astype(np.float32), 44100)  # one second of A4
    assert y.dtype == np.float32 and len(y) == 24000
    peak = np.argmax(np.abs(np.fft.rfft(y)))  # 1 Hz bins over one second
    assert peak == 440 and 0.9 < np.abs(y).max() < 1.1
    assert len(_resample(np.zeros(0, np.float32), 44100)) == 0


def test_each_piece_loses_its_padding_but_keeps_a_short_breath():
    import numpy as np

    from engines import KEEP_HEAD_S, KEEP_TAIL_S, RATE, trim

    voice = np.full(RATE, 0.3, np.float32)  # 1 s of sound
    padded = np.concatenate([np.zeros(int(0.35 * RATE), np.float32), voice, np.zeros(int(0.7 * RATE), np.float32)])
    out = trim(padded)
    assert abs(len(out) / RATE - (1 + KEEP_HEAD_S + KEEP_TAIL_S)) < 0.01
    silent = np.zeros(RATE, np.float32)
    assert len(trim(silent)) == RATE  # nothing to find: left as it is
