"""The server voice's two engines (§5.20), natively on onnxruntime with no PyTorch: Supertonic 3 and Kokoro-82M.

Both turn text into 24 kHz mono float32, one sentence at a time, so the API can stream the first sentence while the
rest are still being made. The shape follows the 6.2 voice demo spike (origin/wbs/6.2-voice-tts-demo,
professor/voice-tts-demo/): load once at start, warm up, then sentence by sentence with the first chunk cut early.

Supertonic's pipeline is the same as web/lib/speech/supertonic.ts (a port of Supertone's MIT helper). Its 44.1 kHz
output is resampled to 24 kHz so the browser plays every server voice the same way.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from collections.abc import Iterator

import numpy as np
import onnxruntime as ort

MODELS = os.environ.get("TTS_MODELS_DIR", "/models")
RATE = 24000
SUPERTONIC_DIR = f"{MODELS}/Supertone/supertonic-3"
KOKORO_DIR = f"{MODELS}/onnx-community/Kokoro-82M-v1.0-ONNX"


def threads(engine: str) -> int:
    """CPU threads per engine. The judging machine has 8 cores; 4 each was the measured sweet spot on an M4."""
    return max(1, int(os.environ.get(f"TTS_THREADS_{engine.upper()}", "4")))


def _session(path: str, n: int) -> ort.InferenceSession:
    so = ort.SessionOptions()
    so.intra_op_num_threads = n
    so.inter_op_num_threads = 1
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    return ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])


# ---------------- sentences ----------------

_SENT = re.compile(r"(.+?[.!?…।](?:\s|$)|.+?\n)", re.S)


def sentences(text: str) -> list[str]:
    """Sentences to speak in order. The first is cut early at a comma (after 24 characters) so the first sound comes
    sooner; a long sentence with no stop is cut at a space after 160 characters. Tiny fragments join the next one."""
    buf, out = " ".join(text.split()), []
    first = True
    while buf:
        m = _SENT.match(buf)
        piece = m.group(1) if m else buf
        if first:
            c = re.search(r"[,;:]\s", buf[24:len(piece)])
            if c:
                piece = buf[: 24 + c.end()]
        if len(piece) > 160:
            i = piece.rfind(" ", 0, 160)
            piece = piece[: i + 1] if i > 40 else piece
        if out and len(out[-1]) < 12:
            out[-1] = f"{out[-1]} {piece.strip()}"
        else:
            out.append(piece.strip())
        buf = buf[len(piece):].strip()
        first = False
    return [s for s in out if re.search(r"\w", s)]


def _resample(x: np.ndarray, src: int, dst: int = RATE) -> np.ndarray:
    """One sentence at a time, by FFT (what scipy.signal.resample does): drop the bins above the new Nyquist, then
    invert at the new length. numpy only, so the image carries no scipy (0.15 GB, 3 Dec)."""
    if src == dst or not len(x):
        return x
    n = len(x)
    m = max(1, round(n * dst / src))
    X = np.fft.rfft(x.astype(np.float64))
    keep = min(len(X), m // 2 + 1)
    return (np.fft.irfft(X[:keep], m) * (m / n)).astype(np.float32)


# ---------------- Supertonic 3 ----------------

class Supertonic:
    id = "supertonic"
    voices = ("F1", "M1")

    def __init__(self) -> None:
        n = threads(self.id)
        t = time.perf_counter()
        self.s = {k: _session(f"{SUPERTONIC_DIR}/onnx/{k}.onnx", n)
                  for k in ("duration_predictor", "text_encoder", "vector_estimator", "vocoder")}
        cfg = json.load(open(f"{SUPERTONIC_DIR}/onnx/tts.json"))
        self.idx = json.load(open(f"{SUPERTONIC_DIR}/onnx/unicode_indexer.json"))
        self.rate = cfg["ae"]["sample_rate"]
        self.chunk = cfg["ae"]["base_chunk_size"] * cfg["ttl"]["chunk_compress_factor"]
        self.ldim = cfg["ttl"]["latent_dim"] * cfg["ttl"]["chunk_compress_factor"]
        self.styles = {}
        for v in self.voices:
            st = json.load(open(f"{SUPERTONIC_DIR}/voice_styles/{v}.json"))
            self.styles[v] = (np.array(st["style_ttl"]["data"], np.float32).reshape(st["style_ttl"]["dims"]),
                              np.array(st["style_dp"]["data"], np.float32).reshape(st["style_dp"]["dims"]))
        self.threads, self.load_s = n, time.perf_counter() - t

    @staticmethod
    def _clean(text: str) -> str:
        t = unicodedata.normalize("NFKD", text)
        for a, b in (("–", "-"), ("—", "-"), ("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"),
                     ("_", " "), ("/", " "), ("#", " "), ("@", " at ")):
            t = t.replace(a, b)
        t = re.sub(r"\s+", " ", t).strip()
        return t if re.search(r"[.!?;:,'\")]$", t) else t + "."

    def speak(self, text: str, voice: str = "F1", steps: int = 5, speed: float = 1.05) -> np.ndarray:
        ttl, dp = self.styles.get(voice) or self.styles["F1"]
        s = f"<en>{self._clean(text)}</en>"
        ids = np.array([[self.idx[ord(c)] if ord(c) < len(self.idx) else -1 for c in s]], np.int64)
        mask = np.ones((1, 1, len(s)), np.float32)
        dur = float(self.s["duration_predictor"].run(None, {"text_ids": ids, "style_dp": dp, "text_mask": mask})[0][0]) / speed
        emb = self.s["text_encoder"].run(None, {"text_ids": ids, "style_ttl": ttl, "text_mask": mask})[0]
        n = max(1, int(np.ceil(int(dur * self.rate) / self.chunk)))
        lm = np.ones((1, 1, n), np.float32)
        xt = np.random.randn(1, self.ldim, n).astype(np.float32)
        total = np.array([steps], np.float32)
        for k in range(steps):
            xt = self.s["vector_estimator"].run(None, {
                "noisy_latent": xt, "text_emb": emb, "style_ttl": ttl, "latent_mask": lm, "text_mask": mask,
                "current_step": np.array([k], np.float32), "total_step": total})[0]
        wav = self.s["vocoder"].run(None, {"latent": xt})[0][0][: int(dur * self.rate)]
        return _resample(wav.astype(np.float32), self.rate)


# ---------------- Kokoro-82M ----------------

class Kokoro:
    id = "kokoro"
    voices = ("af_heart",)

    def __init__(self) -> None:
        from kokoro_onnx import Kokoro as K

        n = threads(self.id)
        t = time.perf_counter()
        # kokoro-onnx wants its voices as one .npz; we ship onnx-community's per-voice raw float32 files
        npz = "/tmp/kokoro-voices.npz"
        np.savez(npz, **{v: np.fromfile(f"{KOKORO_DIR}/voices/{v}.bin", np.float32).reshape(-1, 1, 256)
                         for v in self.voices})
        self.k = K.from_session(_session(f"{KOKORO_DIR}/onnx/model.onnx", n), npz)
        self.threads, self.load_s = n, time.perf_counter() - t

    def speak(self, text: str, voice: str = "af_heart", steps: int = 0, speed: float = 1.0) -> np.ndarray:
        audio, sr = self.k.create(text, voice=voice if voice in self.voices else "af_heart", speed=speed, lang="en-us")
        return _resample(np.asarray(audio, np.float32), sr)


ENGINES = {"supertonic": Supertonic, "kokoro": Kokoro}


# 6 Dec: Supertonic pads each sentence with about 0.35 s of silence before and 0.7 s after. Talk plays a reply one
# line per request, so every line break heard as a ~1.1 s stop. Trim each piece to a short, even breath instead.
TRIM_FLOOR = 0.01  # |sample| below this is silence (float32, full scale 1.0)
KEEP_HEAD_S, KEEP_TAIL_S = 0.05, 0.12


def trim(x: np.ndarray, rate: int = RATE) -> np.ndarray:
    """The piece without its leading and trailing silence, keeping a short head and tail. All silence stays as is."""
    loud = np.flatnonzero(np.abs(x) > TRIM_FLOOR)
    if not loud.size:
        return x
    a = max(0, int(loud[0]) - int(KEEP_HEAD_S * rate))
    b = min(len(x), int(loud[-1]) + 1 + int(KEEP_TAIL_S * rate))
    return x[a:b]


def stream(engine, text: str, voice: str, steps: int) -> Iterator[np.ndarray]:
    """24 kHz float32, one sentence at a time, each trimmed of its padding, with a short pause between sentences."""
    gap = np.zeros(int(0.12 * RATE), np.float32)
    for i, s in enumerate(sentences(text)):
        if i:
            yield gap
        yield trim(engine.speak(s, voice, steps))
