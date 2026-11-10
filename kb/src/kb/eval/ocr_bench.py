"""OCR benchmark on the gold pages. Local OCR runs on all pages; Chandra only on pages marked public."""
import json
import re
import time
from collections import Counter
from pathlib import Path

from rapidfuzz.distance import Levenshtein


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", t.replace("|", " ").replace("*", " ")).strip().lower()


def word_f1(ref: str, hyp: str) -> float:
    a, b = Counter(norm(ref).split()), Counter(norm(hyp).split())
    if not a or not b:
        return 0.0
    ov = sum((a & b).values())
    p, r = ov / sum(b.values()), ov / sum(a.values())
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def cer(ref: str, hyp: str) -> float:
    r, h = norm(ref), norm(hyp)
    return Levenshtein.distance(r, h) / max(len(r), 1)


def run_local(gold_dir: Path, gold: list[dict]) -> dict:
    from rapidocr_onnxruntime import RapidOCR
    eng = RapidOCR()
    out = {}
    for g in gold:
        t = time.time()
        try:
            res, _ = eng(str(gold_dir / "pages" / g["png"]))
        except Exception as e:  # unreadable image: record and keep going
            out[g["id"]] = {"text": "", "secs": 0.0, "error": type(e).__name__}
            continue
        lines = [x[1] for x in (res or [])]
        out[g["id"]] = {"text": "\n".join(lines), "secs": round(time.time() - t, 2)}
    return out


def score(gold: list[dict], hyp: dict) -> list[dict]:
    rows = []
    for g in gold:
        if g["needs_human_reference"] or g["id"] not in hyp:
            continue
        h = hyp[g["id"]]["text"]
        rows.append({"id": g["id"], "stratum": g["stratum"],
                     "word_f1": round(word_f1(g["reference"], h), 3),
                     "cer": round(cer(g["reference"], h), 3),
                     "secs": hyp[g["id"]]["secs"]})
    return rows
