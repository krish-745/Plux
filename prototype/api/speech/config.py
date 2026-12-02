"""Speech settings (Part 5 v4 §5.3, v3 §5.9), all from env and read at run time: changing engine needs
`docker compose up -d`, never a rebuild.

Speech in always runs in the browser (SPEECH_STT picks the model). Speech out (SPEECH_TTS) is Kokoro in the browser by
default, or Indus in the `voice` container (compose profile `indus`), which only the API reaches, or off. Everything is
optional: SPEECH=off hides every speech control, VOICE=off or an engine that fails leaves captions only.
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
    "whisper_hinglish": ("MaybeSomeone19/whisper-tiny-hinglish-onnx", ["en", "hi"], "roman", 64, "q8"),
    "whisper_swift": ("Hirecentive-D3l/Whisper-Hindi2Hinglish-Swift-ONNX", ["en", "hi"], "roman", 107, "q8"),
    "whisper_small_en": ("onnx-community/whisper-small.en", ["en"], "latin", 252, "q8"),
    # WebGPU only: q4f16 (564 MB) takes ~6 s per ask on an M4; on CPU any turbo build took ~19 s (§5.17), so a
    # browser without WebGPU (or without shader-f16) gets STT_FALLBACK instead
    "whisper_turbo": ("onnx-community/whisper-large-v3-turbo", ["en", "hi"], "latin", 564, "q4f16"),
    "moonshine": ("onnx-community/moonshine-base-ONNX", ["en"], "latin", 63, "q8"),
}
STT_DEVICE = {"whisper_turbo": "webgpu"}  # engine -> device; the rest run on WASM (CPU)
STT_FALLBACK = {"whisper_turbo": "whisper_small_en"}  # used where the device above isn't there or fails to load
TTS_ENGINES = ("kokoro", "indus", "off")
KOKORO_MODEL = "onnx-community/Kokoro-82M-v1.0-ONNX"
KOKORO_DTYPES = {"q8": 93, "fp32": 326}  # dtype -> download MB. fp32 is full precision (q8 can sound rough); it fits
#   the 1.2 GB speech budget next to Whisper turbo q4. Transformers.js 3.8.1 has no q8f16 dtype.
KOKORO_VOICES = ("af_heart",)  # only the voice files the web image carries (web/speech-models.lock)
DEFAULT_STT, DEFAULT_TTS, DEFAULT_VOICE, DEFAULT_DTYPE = "whisper_hinglish", "kokoro", "af_heart", "q8"

CREDIT = {
    "kokoro": "Kokoro-82M by hexgrad, Apache-2.0",
    "indus": "Indus Pocket TTS by Indus Labs, derived from Kyutai Pocket TTS, CC-BY-4.0",
}
STT_CREDIT = {
    "whisper_hinglish": "speech recognition by Whisper-tiny Hinglish (Abhishek Gautam), MIT",
    "whisper_swift": "speech recognition by Whisper-Hindi2Hinglish-Swift (Oriserve), Apache-2.0",
    "whisper_small_en": "speech recognition by Whisper small.en (OpenAI), Apache-2.0",
    "whisper_turbo": "speech recognition by Whisper large-v3-turbo (OpenAI), MIT, or Whisper small.en (OpenAI), "
                     "Apache-2.0, on devices without WebGPU",
    "moonshine": "speech recognition by Moonshine (Useful Sensors), MIT",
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
    stt_engine: str  # whisper_hinglish | whisper_swift | whisper_small_en | whisper_turbo | moonshine
    tts_engine: str  # kokoro | indus | off
    kokoro_voice: str
    kokoro_dtype: str
    default_on: bool  # SPEECH_DEFAULT_ON: speech is on for a student who hasn't turned it on or off themselves
    fake: bool  # SPEECH_FAKE: the browser workers return a fixed transcript and silence, no models
    voice: str  # on | off
    voice_url: str
    voice_fake: bool
    confirm_seconds: int
    silence_ms: int


def get_speech_settings() -> SpeechSettings:
    # SPEECH_STT_EN (v3) is ignored: old .env files that still set it get the default STT
    return SpeechSettings(
        speech=_flag("SPEECH", "local"),
        stt_engine=_choice("SPEECH_STT", _flag("SPEECH_STT", DEFAULT_STT), tuple(STT_MODELS), DEFAULT_STT),
        tts_engine=_choice("SPEECH_TTS", _flag("SPEECH_TTS", DEFAULT_TTS), TTS_ENGINES, DEFAULT_TTS),
        kokoro_voice=_choice("SPEECH_KOKORO_VOICE", _flag("SPEECH_KOKORO_VOICE", DEFAULT_VOICE), KOKORO_VOICES,
                             DEFAULT_VOICE),
        kokoro_dtype=_choice("SPEECH_KOKORO_DTYPE", _flag("SPEECH_KOKORO_DTYPE", DEFAULT_DTYPE), tuple(KOKORO_DTYPES),
                             DEFAULT_DTYPE),
        default_on=_flag("SPEECH_DEFAULT_ON", "on") in ("1", "true", "on"),
        fake=_flag("SPEECH_FAKE", "0") in ("1", "true", "on"),
        voice=_flag("VOICE", "on"),
        voice_url=(os.environ.get("VOICE_URL") or "http://voice:8010").rstrip("/"),
        voice_fake=_flag("VOICE_FAKE", "0") in ("1", "true", "on"),
        confirm_seconds=max(5, _int("VOICE_CONFIRM_SECONDS", 20)),
        silence_ms=max(200, _int("VOICE_SILENCE_MS", 700)),
    )


_health: dict = {"at": 0.0, "ok": False}
_lock = threading.Lock()
HEALTH_TTL_S = 20.0


def voice_up() -> bool:
    """Is the Indus voice service there? False unless SPEECH_TTS=indus. Cached for 20 s, so a page load never waits on
    it more than once."""
    s = get_speech_settings()
    if s.voice != "on" or s.tts_engine != "indus":
        return False
    if s.voice_fake:
        return True
    with _lock:
        if time.monotonic() - _health["at"] < HEALTH_TTL_S:
            return bool(_health["ok"])
    ok = False
    try:
        import httpx

        ok = httpx.get(f"{s.voice_url}/health", timeout=1.5).status_code == 200
    except Exception:  # noqa: BLE001 - absent or starting: fall back
        ok = False
    with _lock:
        _health.update(at=time.monotonic(), ok=ok)
    return ok


def startup_check() -> None:
    """One warning at start when Indus is asked for but its container isn't there (§5.12: COMPOSE_PROFILES lives in
    prototype/.env, so compose run from elsewhere silently leaves Indus off)."""
    s = get_speech_settings()
    if s.speech == "local" and s.voice == "on" and s.tts_engine == "indus" and not voice_up():
        log.warning("SPEECH_TTS=indus but the voice service is not reachable; is COMPOSE_PROFILES=indus set?")


def _tts(s: SpeechSettings, enabled: bool) -> dict:
    engine = s.tts_engine if enabled and s.voice == "on" else "off"
    fallback_from = None
    if engine == "indus" and not voice_up():
        engine, fallback_from = "kokoro", "indus"  # the browser confirms Kokoro is in the image (manifest.json)
    if engine == "kokoro":
        return {"engine": "kokoro", "available": True, "fallback_from": fallback_from, "model": KOKORO_MODEL,
                "voice": s.kokoro_voice, "dtype": s.kokoro_dtype, "languages": ["en"], "rate": 24000,
                "download_mb": KOKORO_DTYPES[s.kokoro_dtype]}
    if engine == "indus":
        return {"engine": "indus", "available": True, "fallback_from": None, "voice": "inaya",
                "languages": ["en", "hi"], "rate": 24000, "format": "audio/L16", "download_mb": 0}
    return {"engine": "off", "available": False, "fallback_from": None, "languages": [], "rate": 24000,
            "download_mb": 0}


def _stt(engine: str) -> dict:
    model, langs, script, mb, dtype = STT_MODELS[engine]
    return {"engine": engine, "model": model, "dtype": dtype, "device": STT_DEVICE.get(engine, "wasm"),
            "languages": langs, "script": script, "download_mb": mb}


def payload() -> dict:
    """GET /api/speech/config (§5.3)."""
    s = get_speech_settings()
    enabled = s.speech == "local"
    stt: dict = {}
    if enabled:
        stt = _stt(s.stt_engine)
        if s.stt_engine in STT_FALLBACK:
            stt["fallback"] = _stt(STT_FALLBACK[s.stt_engine])
    tts = _tts(s, enabled)
    credit = "; ".join(c for c in (CREDIT.get(tts["engine"]), STT_CREDIT.get(s.stt_engine) if enabled else None) if c)
    return {"enabled": enabled, "fake": s.fake, "stt": stt, "tts": tts,
            "silence_ms": s.silence_ms, "confirm_seconds": s.confirm_seconds,
            "credit": credit[:1].upper() + credit[1:] if credit else "",
            "disclosure": "The Professor's voice is generated by a model."}
