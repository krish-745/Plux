"""Part 5 v4 §5.9, V4 and V5: score transcripts from evals/speech/transcribe.mjs.

V4, the golden STT set (30 Hinglish and 20 English clips the team records with consent, references in Roman script):
    node evals/speech/transcribe.mjs evals/speech/stt evals/out/stt_whisper.jsonl whisper_hinglish
    node evals/speech/transcribe.mjs evals/speech/stt evals/out/stt_moonshine.jsonl moonshine
    python -m evals.speech.score stt evals/out/stt_whisper.jsonl [--against evals/out/stt_moonshine.jsonl]
  References: evals/speech/stt/refs.jsonl, one {"file": "...wav", "ref": "...", "lang": "hinglish"|"en"} per clip.
  Read the 50 outputs first, then set the WER/CER bars (§5.9). The one bar fixed now: English WER at most Moonshine's
  plus 5 points (--against).

V5, false confirms (200 clips of silence, room noise, TV or other people talking, single breaths), a hard gate:
    node evals/speech/transcribe.mjs evals/speech/noise evals/out/noise.jsonl
    python -m evals.speech.score confirm evals/out/noise.jsonl
  Every transcript goes through the grammar with a decision pending. Bar: 0 confirms or yeses. Exit 1 otherwise.

Recordings never go into the repo session's transcripts or any agent (CLAUDE.md); only these scores do.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _rows(p: str | Path) -> list[dict]:
    return [json.loads(ln) for ln in Path(p).read_text(encoding="utf-8").splitlines() if ln.strip()]


def norm(t: str) -> list[str]:
    """Lowercase words without punctuation. Spelling drift (hai/hain, ki/kii) is real error here: we don't hide it."""
    return re.sub(r"[^\w\s']", " ", (t or "").lower()).split()


def edits(a: list, b: list) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def rates(rows: list[dict], refs: dict[str, dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in rows:
        ref = refs.get(r["file"])
        if not ref:
            continue
        g = out.setdefault(ref.get("lang", "en"), {"words": 0, "werr": 0, "chars": 0, "cerr": 0, "n": 0, "dropped": 0})
        rw, hw = norm(ref["ref"]), norm(r.get("text", ""))
        g["words"] += len(rw)
        g["werr"] += edits(rw, hw)
        rc, hc = list(" ".join(rw)), list(" ".join(hw))
        g["chars"] += len(rc)
        g["cerr"] += edits(rc, hc)
        g["n"] += 1
        g["dropped"] += bool(r.get("dropped"))
    for g in out.values():
        g["wer"] = round(100 * g["werr"] / max(1, g["words"]), 1)
        g["cer"] = round(100 * g["cerr"] / max(1, g["chars"]), 1)
    return out


def cmd_stt(a) -> int:
    refs = {r["file"]: r for r in _rows(a.refs)}
    rows = _rows(a.transcripts)
    if not rows or len(rows) < a.min_clips:
        print("INVALID: no clips" if not rows else f"INVALID: fewer than {a.min_clips} clips")
        return 2
    got = rates(rows, refs)
    for lang, g in sorted(got.items()):
        print(f"{lang}: {g['n']} clips, WER {g['wer']}%, CER {g['cer']}%, dropped by the guard {g['dropped']}")
    missing = sorted(set(refs) - {r["file"] for r in rows})
    if missing:
        print(f"no transcript for {len(missing)} reference clips: {missing[:5]}")
    if a.against:
        base = rates(_rows(a.against), refs).get("en")
        en = got.get("en")
        if base and en:
            ok = en["wer"] <= base["wer"] + 5
            print(f"English WER {en['wer']}% against the baseline's {base['wer']}% (+5 allowed): {'PASS' if ok else 'FAIL'}")
            return 0 if ok else 1
    return 0


def cmd_confirm(a) -> int:
    from prototype.api.voice import grammar

    rows = _rows(a.transcripts)
    if not rows or len(rows) < a.min_clips:
        print("INVALID: no clips" if not rows else f"INVALID: fewer than {a.min_clips} clips")
        return 2
    bad = []
    for r in rows:
        for strict in (False, True):
            m = grammar.match(r.get("text", ""), pending=True, strict=strict)
            if m.command in ("confirm", "yes"):
                bad.append((r["file"], r.get("text"), m.command))
                break
    dropped = sum(bool(r.get("dropped")) for r in rows)
    print(f"{len(rows)} noise clips: {dropped} dropped by the guard, {len(bad)} heard as confirm or yes (bar 0)")
    for f, t, c in bad:
        print(f"  {f}: {t!r} -> {c}")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m evals.speech.score")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stt", help="V4: WER and CER against the golden set")
    s.add_argument("transcripts")
    s.add_argument("--refs", default=str(HERE / "stt" / "refs.jsonl"))
    s.add_argument("--against", help="the Moonshine run on the same clips, for the English bar")
    s.add_argument("--min-clips", type=int, default=1)
    c = sub.add_parser("confirm", help="V5: no noise clip may confirm")
    c.add_argument("transcripts")
    c.add_argument("--min-clips", type=int, default=1)
    a = p.parse_args(argv)
    return cmd_stt(a) if a.cmd == "stt" else cmd_confirm(a)


if __name__ == "__main__":
    sys.exit(main())
