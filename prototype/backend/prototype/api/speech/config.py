"""Speech settings (Part 5 v4 §5.3, v3 §5.9), all from env and read at run time: changing engine needs
`docker compose up -d`, never a rebuild.

Speech in is NVIDIA Parakeet TDT 0.6B v2, run in the student's browser. Speech out (SPEECH_TTS) is Supertonic 3, made
on the server by the `tts` container (SPEECH_TTS_WHERE=server, §5.20), or off. Only the API reaches that container.
Everything is optional: SPEECH=off hides every speech control, VOICE=off or an engine that fails leaves captions only.
Unknown values fall back to the defaults with one log line, never an error at start.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from dataclasses import dataclass

log = logging.getLogger(__name__)

STT_MODELS = {  # engine -> (model repo under /speech/models/, languages, script, download MB incl. runtime, dtype)
    # NVIDIA Parakeet TDT 0.6B v2 int8 through parakeet.js (its own onnxruntime-web), WASM on any CPU. English only.
    # About 0.1-0.2 s per question natively (§5.19). The web image carries it (frontend/scripts/fetch-speech.sh).
    "parakeet": ("ysdede/parakeet-tdt-0.6b-v2-onnx", ["en"], "latin", 661, "int8"),
}
TTS_ENGINES = ("supertonic", "off")
# Supertonic 3 (Supertone): 4 ONNX files, OpenRAIL-M weights. Steps trade speed for quality (the vendor uses 5).
SUPERTONIC_MODEL = "Supertone/supertonic-3"
SUPERTONIC_VOICES = ("F1", "M1")  # only the style files the web image carries
SUPERTONIC_MB = 398
# Where a browser-made voice would run: webgpu, or the CPU where there is none. Parakeet stays on the CPU: its int8
# build was 2x slower on WebGPU.
TTS_DEVICES = ("webgpu", "wasm")
DEFAULT_STT, DEFAULT_TTS = "parakeet", "supertonic"
# §5.20: server (default): the `tts` container makes the voice natively on the CPU and streams it sentence by sentence
# (Supertonic ~0.12x real time on 4 threads, first sound ~0.3-0.5 s), so the browser downloads no voice model and a
# CPU-only laptop doesn't fall behind. With the container down the payload says so and the reply stays as captions.
TTS_WHERE = ("server", "browser")
SERVER_RATE = 24000

CREDIT = {"supertonic": "Supertonic 3 by Supertone, OpenRAIL-M"}
STT_CREDIT = {
    "parakeet": "speech recognition by Parakeet TDT 0.6B v2 (NVIDIA), CC-BY-4.0, ONNX by ysdede, run with parakeet.js, MIT",
}


def _flag(name: str, default: str) -> str:
    return (os.environ.get(name) or default).strip().lower()


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


_warned: set[str] = set()


def _choice(name: str, value: str, allowed, default: str) -> str:
    if value in allowed:
        return value
    if name not in _warned:  # one log line per setting, not one per request
        _warned.add(name)
        log.warning("%s=%r is not one of %s; using %r", name, value, ", ".join(allowed), default)
    return default


@dataclass(frozen=True)
class SpeechSettings:
    speech: str  # local | off
    stt_engine: str  # parakeet
    tts_engine: str  # supertonic | off
    tts_where: str  # SPEECH_TTS_WHERE: server | browser
    tts_url: str  # TTS_URL: the tts container
    supertonic_voice: str  # SPEECH_SUPERTONIC_VOICE: F1 | M1
    supertonic_steps: int  # SPEECH_SUPERTONIC_STEPS: 2..10 denoising steps; more is slower and cleaner
    tts_device: str  # SPEECH_TTS_DEVICE: webgpu (default, CPU where there is none) | wasm (always the CPU)
    default_on: bool  # SPEECH_DEFAULT_ON: speech is on for a student who hasn't turned it on or off themselves
    fake: bool  # SPEECH_FAKE: the browser workers return a fixed transcript and silence, no models
    voice: str  # on | off
    voice_fake: bool  # VOICE_FAKE: 200 ms of silence per line, no tts container (tests, CI)
    confirm_seconds: int
    silence_ms: int


def get_speech_settings() -> SpeechSettings:
    # SPEECH_STT_EN (v3) is ignored: old .env files that still set it get the default STT
    return SpeechSettings(
        speech=_flag("SPEECH", "local"),
        stt_engine=_choice("SPEECH_STT", _flag("SPEECH_STT", DEFAULT_STT), tuple(STT_MODELS), DEFAULT_STT),
        tts_engine=_choice("SPEECH_TTS", _flag("SPEECH_TTS", DEFAULT_TTS), TTS_ENGINES, DEFAULT_TTS),
        tts_where=_choice("SPEECH_TTS_WHERE", _flag("SPEECH_TTS_WHERE", "server"), TTS_WHERE, "server"),
        tts_url=(os.environ.get("TTS_URL") or "http://tts:8020").rstrip("/"),
        supertonic_voice=_choice("SPEECH_SUPERTONIC_VOICE", _flag("SPEECH_SUPERTONIC_VOICE", "F1").upper(),
                                 SUPERTONIC_VOICES, "F1"),
        supertonic_steps=min(10, max(2, _int("SPEECH_SUPERTONIC_STEPS", 5))),
        tts_device=_choice("SPEECH_TTS_DEVICE", _flag("SPEECH_TTS_DEVICE", "webgpu"), TTS_DEVICES, "webgpu"),
        default_on=_flag("SPEECH_DEFAULT_ON", "on") in ("1", "true", "on"),
        fake=_flag("SPEECH_FAKE", "0") in ("1", "true", "on"),
        voice=_flag("VOICE", "on"),
        voice_fake=_flag("VOICE_FAKE", "0") in ("1", "true", "on"),
        confirm_seconds=max(5, _int("VOICE_CONFIRM_SECONDS", 20)),
        silence_ms=max(200, _int("VOICE_SILENCE_MS", 700)),
    )


_health: dict = {"at": 0.0, "ok": False}
_lock = threading.Lock()
HEALTH_TTL_S = 20.0


_server: dict = {"at": 0.0, "body": None}


def server_voice() -> dict | None:
    """The tts container's /health body ({"engines": {...}}), or None when it isn't there. Cached for 20 s.
    VOICE_FAKE answers for it, so tests and CI need no container."""
    s = get_speech_settings()
    if s.voice != "on":
        return None
    if s.voice_fake:
        return {"ok": True, "fake": True, "engines": {e: {"voices": [], "threads": 0, "load_s": 0, "warm_s": 0}
                                                     for e in ("supertonic",)}}
    with _lock:
        if time.monotonic() - _server["at"] < HEALTH_TTL_S:
            return _server["body"]
    body = None
    try:
        import httpx

        r = httpx.get(f"{s.tts_url}/health", timeout=1.5)
        body = r.json() if r.status_code == 200 else None
    except Exception:  # noqa: BLE001 - absent or starting: the browser voice
        body = None
    with _lock:
        _server.update(at=time.monotonic(), body=body)
    return body


def server_has(engine: str) -> bool:
    body = server_voice()
    return bool(body and engine in (body.get("engines") or {}))


def startup_check() -> None:
    """Nothing to check at start: the tts container is asked for its health on first use (server_voice)."""
    return None


def _tts(s: SpeechSettings, enabled: bool) -> dict:
    engine = s.tts_engine if enabled and s.voice == "on" else "off"
    fallback_from = None
    if engine == "supertonic" and s.tts_where == "server":
        if server_has(engine):
            return {"engine": engine, "where": "server", "available": True, "fallback_from": None,
                    "model": SUPERTONIC_MODEL, "voice": s.supertonic_voice, "steps": s.supertonic_steps,
                    "languages": ["en"], "rate": SERVER_RATE, "format": "audio/L16", "download_mb": 0}
        fallback_from = "server"
    if engine == "supertonic":
        return {"engine": "supertonic", "where": "browser", "available": True, "fallback_from": fallback_from,
                "model": SUPERTONIC_MODEL,
                "voice": s.supertonic_voice, "steps": s.supertonic_steps, "device": s.tts_device,
                "languages": ["en"], "rate": 44100,
                "download_mb": SUPERTONIC_MB}
    return {"engine": "off", "where": None, "available": False, "fallback_from": None, "languages": [], "rate": 24000,
            "download_mb": 0}


def _stt(engine: str) -> dict:
    model, langs, script, mb, dtype = STT_MODELS[engine]
    return {"engine": engine, "model": model, "dtype": dtype, "device": "wasm",
            "languages": langs, "script": script, "download_mb": mb}


def payload() -> dict:
    """GET /api/speech/config (§5.3)."""
    s = get_speech_settings()
    enabled = s.speech == "local"
    stt: dict = {}
    if enabled:
        stt = _stt(s.stt_engine)
    tts = _tts(s, enabled)
    credit = "; ".join(c for c in (CREDIT.get(tts["engine"]), STT_CREDIT.get(s.stt_engine) if enabled else None) if c)
    return {"enabled": enabled, "fake": s.fake, "stt": stt, "tts": tts,
            "silence_ms": s.silence_ms, "confirm_seconds": s.confirm_seconds,
            "credit": credit[:1].upper() + credit[1:] if credit else "",
            "disclosure": "The Professor's voice is generated by a model."}
