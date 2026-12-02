"""R-100: transcribe a folder of WAV clips with Parakeet TDT 0.6B v2 int8, the same files the web image ships
(evals/out/speech-models/ysdede/..., fetched by fetch-eval-models.sh), through onnx-asr on native CPU. Writes the
same rows as transcribe.mjs, so score.py reads both:

    uv run --no-project --with onnx-asr --with onnxruntime --with numpy python -m evals.speech.transcribe_parakeet \\
        evals/out/svarah evals/out/svarah_parakeet.jsonl --quiet
    python -m evals.speech.score stt evals/out/svarah_parakeet.jsonl --refs evals/out/svarah/refs.jsonl

The browser runs the same model through parakeet.js (prototype/web/lib/speech/parakeet.ts); words can differ slightly
between the two decoders, and the browser's guard (guard.ts) is not applied here. --quiet prints no transcript text:
use it on the team's own recordings (CLAUDE.md).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import wave
from pathlib import Path

import numpy as np

MODEL_DIR = Path(__file__).resolve().parents[1] / "out" / "speech-models" / "ysdede" / "parakeet-tdt-0.6b-v2-onnx"


def read_wav(p: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(p)) as w:
        sw, ch, rate, n = w.getsampwidth(), w.getnchannels(), w.getframerate(), w.getnframes()
        a = np.frombuffer(w.readframes(n), dtype={2: np.int16, 4: np.int32}[sw]).astype(np.float32)
    a /= 32768.0 if sw == 2 else 2147483648.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    if rate != 16000:  # linear resample: Svarah is 16 kHz already; this is for anything else
        a = np.interp(np.arange(0, len(a), rate / 16000), np.arange(len(a)), a).astype(np.float32)
    return a, 16000


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m evals.speech.transcribe_parakeet")
    p.add_argument("clips")
    p.add_argument("out")
    p.add_argument("--quiet", action="store_true")
    a = p.parse_args(argv)
    if not (MODEL_DIR / "encoder-model.int8.onnx").exists():
        print("Run sh evals/speech/fetch-eval-models.sh first.", file=sys.stderr)
        return 2
    import onnx_asr

    model = onnx_asr.load_model("nemo-parakeet-tdt-0.6b-v2", str(MODEL_DIR), quantization="int8")
    rows, times = [], []
    for f in sorted(x for x in Path(a.clips).iterdir() if x.suffix.lower() == ".wav"):
        audio, rate = read_wav(f)
        t0 = time.perf_counter()
        text = str(model.recognize(audio, sample_rate=rate)).strip()
        ms = round((time.perf_counter() - t0) * 1000)
        times.append(ms)
        rows.append({"file": f.name, "engine": "parakeet", "text": text, "dropped": None,
                     "seconds": round(len(audio) / rate, 2), "ms": ms})
        if not a.quiet:
            print(f"{f.name}\t\t{text}")
    Path(a.out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    times.sort()
    if times:
        print(f"{len(rows)} clips -> {a.out}; per clip p50 {times[len(times) // 2]} ms, "
              f"p90 {times[min(len(times) - 1, -(-len(times) * 9 // 10) - 1)]} ms (native CPU; the first clip includes warm-up)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
