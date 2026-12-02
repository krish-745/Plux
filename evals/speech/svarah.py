"""R-100 (PRD v2 05b): a public Indian-accented English test set for the STT comparison, until the team records its own
30 sentences. Svarah (AI4Bharat, arXiv 2305.15760): 9.6 h of read English from 117 speakers across India.

The dataset is gated on Hugging Face. Accept its terms once at https://huggingface.co/datasets/ai4bharat/Svarah, then
run from your own shell, so the token never enters an agent's session:

    ! HF_TOKEN=hf_... uv run --no-project --with pyarrow python -m evals.speech.svarah --n 100

It writes `evals/out/svarah/<id>.wav` and `evals/out/svarah/refs.jsonl` ({"file", "ref", "lang": "en"} per clip). Git
ignores `evals/out/`, and nothing here is committed or sent anywhere. It prints counts only, never transcripts. The
licence line from the dataset card goes to `evals/out/svarah/LICENSE.txt`; read it before quoting results publicly.

Then, per model (see transcribe.mjs):
    SPEECH_MODELS_DIR=evals/out/speech-models node evals/speech/transcribe.mjs evals/out/svarah \
        evals/out/svarah_whisper_turbo.jsonl whisper_turbo --quiet
    python -m evals.speech.score stt evals/out/svarah_whisper_turbo.jsonl --refs evals/out/svarah/refs.jsonl
"""

from __future__ import annotations

import argparse
import io
import json
import os
import random
import re
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

REPO = "ai4bharat/Svarah"
REV = "ebbf7777fe771490696a3f7b007097606fa8c924"  # pinned 2026-12-02
SHARD = "data/test-00000-of-00003.parquet"  # one of three shards is plenty for 100 clips
OUT = Path(__file__).resolve().parents[1] / "out" / "svarah"


def _get(path: str, token: str) -> bytes:
    req = urllib.request.Request(f"https://huggingface.co/datasets/{REPO}/resolve/{REV}/{path}",
                                 headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req) as r:  # noqa: S310 - fixed https host
        return r.read()


def _wav_bytes(audio) -> bytes:
    """The parquet's audio cell: {'bytes': ..., 'path': ...} holding a WAV (HF Audio feature)."""
    b = audio.get("bytes") if isinstance(audio, dict) else audio
    if not b or b[:4] != b"RIFF":
        raise ValueError("audio cell is not WAV bytes; this script expects the HF Audio feature")
    return b


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m evals.speech.svarah")
    p.add_argument("--n", type=int, default=100, help="clips to keep, spread across speakers' primary languages")
    p.add_argument("--max-seconds", type=float, default=30.0, help="Whisper hears at most 30 s; skip longer clips")
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args(argv)
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("Set HF_TOKEN in your own shell (after accepting the terms on the dataset page).", file=sys.stderr)
        return 2
    import pyarrow.parquet as pq

    OUT.mkdir(parents=True, exist_ok=True)
    card = _get("README.md", token).decode("utf-8", "replace")
    lic = [ln.strip() for ln in card.splitlines() if re.match(r"\s*licen[cs]e\s*:", ln, re.I)]
    (OUT / "LICENSE.txt").write_text("\n".join(lic) or "no licence line on the dataset card; check before sharing\n")

    table = pq.read_table(io.BytesIO(_get(SHARD, token)))
    cols = table.column_names
    text_col = next(c for c in ("text", "transcript", "sentence") if c in cols)
    audio_col = next(c for c in ("audio", "audio_filepath") if c in cols)
    group_col = next((c for c in ("primary_language", "native_place_state", "speaker_id") if c in cols), None)
    dur_col = next((c for c in ("duration", "audio_duration") if c in cols), None)
    rows = table.to_pylist()

    by_group: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        if dur_col and r.get(dur_col) and float(r[dur_col]) > a.max_seconds:
            continue
        by_group[str(r.get(group_col)) if group_col else "all"].append(i)
    rng = random.Random(a.seed)
    for ids in by_group.values():
        rng.shuffle(ids)
    picked: list[int] = []
    while len(picked) < a.n and any(by_group.values()):  # round-robin across groups: every accent gets a share
        for g in sorted(by_group):
            if by_group[g] and len(picked) < a.n:
                picked.append(by_group[g].pop())

    refs = []
    for k, i in enumerate(picked):
        name = f"svarah_{k:03d}.wav"
        (OUT / name).write_bytes(_wav_bytes(rows[i][audio_col]))
        refs.append({"file": name, "ref": rows[i][text_col], "lang": "en",
                     "group": str(rows[i].get(group_col)) if group_col else None})
    (OUT / "refs.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in refs), encoding="utf-8")
    groups = len({r["group"] for r in refs})
    print(f"{len(refs)} clips from {groups} {group_col or 'group'} values -> {OUT}; licence: {OUT / 'LICENSE.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
