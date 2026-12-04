"""Local voice server for the Board demo.

TTS: Supertonic 3 (ONNX, CPU).  STT: NVIDIA Parakeet tdt-0.6b-v3 (ONNX, CPU, via onnx-asr).
Runs on 127.0.0.1:8098. No cloud calls: models are loaded from VOICE_MODELS_DIR.
"""
from __future__ import annotations

import glob
import io
import os
import shutil
import subprocess
import time
from contextlib import asynccontextmanager
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")

import numpy as np  # noqa: E402
from starlette.concurrency import run_in_threadpool
from fastapi import FastAPI, File, HTTPException, UploadFile  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import Response  # noqa: E402
from pydantic import BaseModel  # noqa: E402

MODELS_DIR = Path(os.environ.get("VOICE_MODELS_DIR", Path.home() / ".funda" / "voice-models"))
PORT = 8098
ALLOWED_ORIGINS = ["http://localhost:8099", "http://127.0.0.1:8099"]
MAX_TTS_CHARS = 1500
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
TTS_STEPS = int(os.environ.get("VOICE_TTS_STEPS", "5"))  # package default is 8; 5 is faster, still clear

STATE: dict = {"tts": None, "stt": None, "styles": {}, "load_ms": {}, "sample_rate": 44100}


def find_ffmpeg() -> str | None:
    found = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg")
    if found:
        return found
    pattern = str(Path.home() / "AppData/Local/Microsoft/WinGet/Packages/*FFmpeg*/**/bin/ffmpeg.exe")
    hits = glob.glob(pattern, recursive=True)
    return hits[0] if hits else None


def load_models() -> None:
    from onnx_asr import load_model
    from supertonic import TTS

    t = time.perf_counter()
    tts = TTS(model="supertonic-3", model_dir=MODELS_DIR / "supertonic-3", auto_download=False)
    STATE["tts"] = tts
    STATE["sample_rate"] = tts.sample_rate
    STATE["load_ms"]["tts"] = round((time.perf_counter() - t) * 1000)
    t = time.perf_counter()
    STATE["stt"] = load_model("nemo-parakeet-tdt-0.6b-v3", MODELS_DIR / "parakeet-tdt-0.6b-v3")
    STATE["load_ms"]["stt"] = round((time.perf_counter() - t) * 1000)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.environ.get("VOICE_LOCAL_NO_LOAD") != "1":
        load_models()
    yield


app = FastAPI(title="funda voice_local", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class TtsIn(BaseModel):
    text: str
    voice: str | None = None
    lang: str | None = None


def _rss_mb() -> float | None:
    try:
        import psutil

        return round(psutil.Process().memory_info().rss / 1048576, 1)
    except Exception:
        return None


def _style(name: str):
    styles = STATE["styles"]
    if name not in styles:
        styles[name] = STATE["tts"].get_voice_style(name)
    return styles[name]


def _to_wav_bytes(samples: np.ndarray, rate: int) -> bytes:
    import soundfile as sf

    buf = io.BytesIO()
    sf.write(buf, samples, rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def decode_audio(data: bytes) -> np.ndarray:
    """Any browser/wav audio -> mono float32 at 16 kHz. Uses ffmpeg when present."""
    ffmpeg = find_ffmpeg()
    if ffmpeg:
        p = subprocess.run(
            [ffmpeg, "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", "16000", "pipe:1"],
            input=data, capture_output=True, timeout=60,
        )
        if p.returncode != 0 or not p.stdout:
            raise ValueError("ffmpeg could not decode the audio")
        return np.frombuffer(p.stdout, dtype=np.float32).copy()
    # No ffmpeg: wav/flac/ogg only (soundfile). Browser webm/opus needs ffmpeg.
    import soundfile as sf

    audio, rate = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
    audio = audio.mean(axis=1)
    if rate != 16000:
        n = int(len(audio) * 16000 / rate)
        audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
    return audio


@app.get("/health")
def health():
    return {
        "ok": STATE["tts"] is not None and STATE["stt"] is not None,
        "tts": {"model": "supertonic-3", "loaded": STATE["tts"] is not None,
                "voices": sorted(["F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5"])},
        "stt": {"model": "parakeet-tdt-0.6b-v3", "loaded": STATE["stt"] is not None},
        "load_ms": STATE["load_ms"],
        "rss_mb": _rss_mb(),
        "ffmpeg": bool(find_ffmpeg()),
    }


@app.post("/tts")
def tts(body: TtsIn):
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "text is empty")
    if len(text) > MAX_TTS_CHARS:
        raise HTTPException(413, f"text longer than {MAX_TTS_CHARS} characters")
    if STATE["tts"] is None:
        raise HTTPException(503, "tts model not loaded")
    voice = body.voice or "F1"
    try:
        style = _style(voice)
    except Exception:
        raise HTTPException(400, f"unknown voice {voice}")
    wav, _dur = STATE["tts"].synthesize(text, voice_style=style, lang=body.lang or "en", total_steps=TTS_STEPS)
    samples = np.asarray(wav, dtype=np.float32).reshape(-1)
    return Response(_to_wav_bytes(samples, STATE["sample_rate"]), media_type="audio/wav")


@app.post("/stt")
async def stt(audio: UploadFile = File(...)):
    if STATE["stt"] is None:
        raise HTTPException(503, "stt model not loaded")
    data = await audio.read()
    if not data:
        raise HTTPException(400, "empty audio")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "audio too large")
    t = time.perf_counter()
    try:  # decode and recognise off the event loop, so /health and /tts still answer meanwhile
        samples = await run_in_threadpool(decode_audio, data)
    except Exception as exc:
        raise HTTPException(415, f"cannot decode audio: {exc}")
    if samples.size < 1600:
        return {"text": "", "ms": 0}
    text = await run_in_threadpool(STATE["stt"].recognize, samples, sample_rate=16000)
    if not isinstance(text, str):
        text = getattr(text, "text", str(text))
    return {"text": text.strip(), "ms": round((time.perf_counter() - t) * 1000)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="info")
