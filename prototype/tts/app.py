"""The server voice (§5.20): Supertonic 3 and Kokoro-82M, natively on CPU, streamed sentence by sentence.

    POST /tts/stream {text, lang, engine, voice, steps}  ->  audio/L16;rate=24000, mono 16-bit PCM, one sentence per chunk
    GET  /health  ->  engines loaded, their threads and load times

The same contract as voice/app.py (Indus), so the API's proxy and the browser's player serve both. Reachable only on
the compose network; the API is its only caller. It talks to nothing: the model files were copied in at build
(models.lock, SHA-256 checked) and nothing here opens a socket. Both engines load and warm up at start, so a student's
first line pays no first-call cost. One synthesis at a time per engine; a request waits up to 5 s, then gets 503 and
the line stays as captions. A client that disconnects stops the synthesis between sentences. TTS_FAKE=1 returns
200 ms of silence with no model loaded (tests, CI).

Supertonic 3 weights: OpenRAIL-M (Supertone; LICENSE ships with them; use restrictions apply). Kokoro-82M: Apache-2.0
(hexgrad), run through kokoro-onnx (MIT), whose phonemiser is espeak-ng (GPL-3.0, a separate shared library).
"""

from __future__ import annotations

import hashlib
import os
import threading
import time
from collections import OrderedDict
from collections.abc import Iterator

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask
from pydantic import BaseModel, Field

import engines as E

FAKE = os.environ.get("TTS_FAKE", "0") in ("1", "true", "on")
WANT = [e for e in os.environ.get("TTS_ENGINES", "supertonic,kokoro").split(",") if e in E.ENGINES]
WAIT_S = 5.0
CACHE_BYTES = 64 * 1024 * 1024
MEDIA = "audio/L16;rate=24000;channels=1"

app = FastAPI(title="Funda server voice")
_engines: dict = {}
_busy = {e: threading.Semaphore(1) for e in E.ENGINES}


STALE_S = 30.0  # no line takes this long; a turn held longer was dropped mid-stream and is reclaimed
_holds: dict[str, tuple[float, "_Hold"]] = {}


def _acquire(engine: str) -> bool:
    if _busy[engine].acquire(timeout=WAIT_S):
        return True
    held = _holds.get(engine)
    if held and time.monotonic() - held[0] > STALE_S:
        held[1].release()
        return _busy[engine].acquire(timeout=WAIT_S)
    return False


class _Hold:
    """The engine's turn, released exactly once: when synthesis ends, or when the response ends even though its
    stream never started (a client that hung up before the first byte used to keep the voice busy for good)."""

    def __init__(self, engine: str) -> None:
        self.engine, self._lock, self._done = engine, threading.Lock(), False
        _holds[engine] = (time.monotonic(), self)

    def release(self) -> None:
        with self._lock:
            if self._done:
                return
            self._done = True
        _busy[self.engine].release()
_warm_s: dict[str, float] = {}
_cache: OrderedDict[str, bytes] = OrderedDict()
_cache_size = 0
_cache_lock = threading.Lock()


class TTSIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    lang: str = "en"
    engine: str = "supertonic"
    voice: str = ""
    steps: int = Field(default=5, ge=2, le=10)
    fresh: bool = False  # Admin > Speech lab: make it again, so the timing is the model's and not the cache's


@app.on_event("startup")
def startup() -> None:
    if FAKE:
        return
    for name in WANT:
        eng = E.ENGINES[name]()
        t = time.perf_counter()
        eng.speak("Warming up the voice.", eng.voices[0], 5)  # the first call pays onnxruntime's one-off costs
        _warm_s[name] = time.perf_counter() - t
        _engines[name] = eng


def _key(b: TTSIn, voice: str) -> str:
    steps = b.steps if b.engine == "supertonic" else 0  # Kokoro has no steps: one cache entry per line
    return hashlib.sha256(f"{b.engine}|{voice}|{steps}|{b.text}".encode()).hexdigest()


def _remember(key: str, pcm: bytes) -> None:
    global _cache_size
    with _cache_lock:
        if key in _cache or len(pcm) > CACHE_BYTES // 8:
            return
        _cache[key] = pcm
        _cache_size += len(pcm)
        while _cache_size > CACHE_BYTES:
            _, old = _cache.popitem(last=False)
            _cache_size -= len(old)


def _pcm16(x: np.ndarray) -> bytes:
    return (np.clip(x, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()


def _synth(eng, b: TTSIn, voice: str, key: str, hold: _Hold) -> Iterator[bytes]:
    parts: list[bytes] = []
    complete = False
    try:
        for chunk in E.stream(eng, b.text, voice, b.steps):
            pcm = _pcm16(chunk)
            parts.append(pcm)
            yield pcm
        complete = True
    finally:  # a client that disconnects closes this generator: synthesis stops before the next sentence
        hold.release()
        if complete:
            _remember(key, b"".join(parts))


@app.post("/tts/stream")
def tts_stream(body: TTSIn):
    if body.engine not in E.ENGINES:
        raise HTTPException(422, f"engine must be one of {sorted(E.ENGINES)}")
    if FAKE:
        return StreamingResponse(iter([b"\x00\x00" * (E.RATE // 5)]), media_type=MEDIA)
    eng = _engines.get(body.engine)
    if eng is None:
        raise HTTPException(503, f"{body.engine} is not loaded in this container")
    voice = body.voice if body.voice in eng.voices else eng.voices[0]
    key = _key(body, voice)
    with _cache_lock:
        hit = None if body.fresh else _cache.get(key)
        if hit is not None:
            _cache.move_to_end(key)
    if hit is not None:
        return StreamingResponse(iter([hit]), media_type=MEDIA, headers={"x-cache": "hit"})
    if not _acquire(body.engine):
        raise HTTPException(503, "the voice is busy; showing text only")
    hold = _Hold(body.engine)
    return StreamingResponse(_synth(eng, body, voice, key, hold), media_type=MEDIA, background=BackgroundTask(hold.release))


@app.get("/health")
def health() -> dict:
    if not FAKE and len(_engines) < len(WANT):
        raise HTTPException(503, "loading")
    return {"ok": True, "fake": FAKE, "rate": E.RATE,
            "engines": {n: {"voices": list(e.voices), "threads": e.threads, "load_s": round(e.load_s, 2),
                            "warm_s": round(_warm_s.get(n, 0), 2)} for n, e in _engines.items()}}
